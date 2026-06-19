import os
import uuid
import time
from redislite.falkordb_client import FalkorDB

class Blackboard:
    def __init__(self, db_path='blackboard.db', graph_name='agent_swarm'):
        self.db_path = db_path
        self.graph_name = graph_name
        self.db = FalkorDB(self.db_path)
        self.graph = self.db.select_graph(self.graph_name)

    def clear(self):
        """Clears the graph database."""
        try:
            self.graph.query("MATCH (n) DETACH DELETE n")
            return True
        except Exception as e:
            print(f"Error clearing database: {e}")
            return False

    def register_agent(self, name, description, model, skills):
        """
        Registers an agent and its skills in the database.
        skills: list of dicts, e.g. [{'name': 'search', 'description': 'searches the web'}]
        """
        query = """
        MERGE (a:Agent {name: $name})
        SET a.description = $description, a.model = $model
        WITH a
        UNWIND $skills as skill_data
        MERGE (s:Skill {name: skill_data.name})
        SET s.description = skill_data.description
        MERGE (a)-[:HAS_SKILL]->(s)
        """
        try:
            self.graph.query(query, {
                'name': name,
                'description': description,
                'model': model,
                'skills': skills
            })
            return True
        except Exception as e:
            print(f"Error registering agent {name}: {e}")
            return False

    def create_task(self, description, parent_id=None, dependency_ids=None):
        """Creates a new task in the blackboard."""
        task_id = str(uuid.uuid4())
        created_at = time.time()
        
        query = """
        CREATE (t:Task {id: $id, description: $description, status: "PENDING", created_at: $created_at})
        """
        try:
            self.graph.query(query, {
                'id': task_id,
                'description': description,
                'created_at': created_at
            })
            
            if parent_id:
                # Add subtask relationship
                subtask_query = """
                MATCH (t:Task {id: $task_id}), (p:Task {id: $parent_id})
                CREATE (t)-[:SUBTASK_OF]->(p)
                """
                self.graph.query(subtask_query, {'task_id': task_id, 'parent_id': parent_id})
                
            if dependency_ids:
                # Add dependency relationships
                for dep_id in dependency_ids:
                    dep_query = """
                    MATCH (t:Task {id: $task_id}), (dep:Task {id: $dep_id})
                    CREATE (t)-[:DEPENDS_ON]->(dep)
                    """
                    self.graph.query(dep_query, {'task_id': task_id, 'dep_id': dep_id})
                    
            return task_id
        except Exception as e:
            print(f"Error creating task: {e}")
            return None

    def get_pending_tasks(self):
        """
        Returns a list of tasks that are PENDING and have no uncompleted dependencies.
        """
        query = """
        MATCH (t:Task {status: "PENDING"})
        WHERE NOT (t)-[:DEPENDS_ON]->(:Task {status: "PENDING"}) 
          AND NOT (t)-[:DEPENDS_ON]->(:Task {status: "ASSIGNED"})
        RETURN t.id, t.description
        """
        try:
            res = self.graph.query(query)
            tasks = []
            for record in res.result_set:
                tasks.append({
                    'id': record[0],
                    'description': record[1]
                })
            return tasks
        except Exception as e:
            print(f"Error fetching pending tasks: {e}")
            return []

    def post_bid(self, agent_name, task_id, confidence, reason):
        """Allows an agent to submit a bid for a task."""
        query = """
        MATCH (a:Agent {name: $agent_name}), (t:Task {id: $task_id})
        MERGE (a)-[c:CLAIMS]->(t)
        SET c.status = "PENDING", c.confidence = toFloat($confidence), c.reason = $reason, c.bid_at = $bid_at
        """
        try:
            self.graph.query(query, {
                'agent_name': agent_name,
                'task_id': task_id,
                'confidence': confidence,
                'reason': reason,
                'bid_at': time.time()
            })
            return True
        except Exception as e:
            print(f"Error posting bid from {agent_name} for task {task_id}: {e}")
            return False

    def get_bids_for_task(self, task_id):
        """Fetches all bids submitted for a task."""
        query = """
        MATCH (a:Agent)-[c:CLAIMS]->(t:Task {id: $task_id})
        RETURN a.name, c.confidence, c.reason, c.status
        """
        try:
            res = self.graph.query(query, {'task_id': task_id})
            bids = []
            for record in res.result_set:
                bids.append({
                    'agent_name': record[0],
                    'confidence': float(record[1]),
                    'reason': record[2],
                    'status': record[3]
                })
            return bids
        except Exception as e:
            print(f"Error fetching bids for task {task_id}: {e}")
            return []

    def assign_task(self, agent_name, task_id):
        """Assigns the task to the specified agent and rejects all other bids."""
        assign_query = """
        MATCH (a:Agent {name: $agent_name})-[c:CLAIMS]->(t:Task {id: $task_id})
        SET c.status = "APPROVED", t.status = "ASSIGNED", t.assigned_agent = $agent_name
        """
        reject_query = """
        MATCH (other:Agent)-[c:CLAIMS]->(t:Task {id: $task_id})
        WHERE other.name <> $agent_name
        SET c.status = "REJECTED"
        """
        try:
            self.graph.query(assign_query, {'agent_name': agent_name, 'task_id': task_id})
            self.graph.query(reject_query, {'agent_name': agent_name, 'task_id': task_id})
            return True
        except Exception as e:
            print(f"Error assigning task {task_id} to {agent_name}: {e}")
            return False

    def complete_task(self, task_id, result):
        """Marks a task as completed and stores the result."""
        query = """
        MATCH (t:Task {id: $task_id})
        SET t.status = "COMPLETED", t.result = $result, t.completed_at = $completed_at
        """
        try:
            self.graph.query(query, {
                'task_id': task_id,
                'result': result,
                'completed_at': time.time()
            })
            return True
        except Exception as e:
            print(f"Error completing task {task_id}: {e}")
            return False

    def fail_task(self, task_id, error):
        """Marks a task as failed and stores the error details."""
        query = """
        MATCH (t:Task {id: $task_id})
        SET t.status = "FAILED", t.error = $error, t.failed_at = $failed_at
        """
        try:
            self.graph.query(query, {
                'task_id': task_id,
                'error': error,
                'failed_at': time.time()
            })
            return True
        except Exception as e:
            print(f"Error failing task {task_id}: {e}")
            return False

    def add_knowledge(self, agent_name, task_id, content):
        """Registers new knowledge produced by an agent while working on a task."""
        knowledge_id = str(uuid.uuid4())
        created_at = time.time()
        
        create_k = """
        CREATE (k:Knowledge {id: $id, content: $content, created_at: $created_at})
        """
        link_agent = """
        MATCH (k:Knowledge {id: $k_id}), (a:Agent {name: $agent_name})
        CREATE (a)-[:PRODUCED]->(k)
        """
        link_task = """
        MATCH (k:Knowledge {id: $k_id}), (t:Task {id: $task_id})
        CREATE (t)-[:REFERENCES]->(k)
        """
        try:
            self.graph.query(create_k, {'id': knowledge_id, 'content': content, 'created_at': created_at})
            self.graph.query(link_agent, {'k_id': knowledge_id, 'agent_name': agent_name})
            if task_id:
                self.graph.query(link_task, {'k_id': knowledge_id, 'task_id': task_id})
            return knowledge_id
        except Exception as e:
            print(f"Error adding knowledge: {e}")
            return None

    def get_related_knowledge(self, task_id):
        """
        Fetches all knowledge produced by dependencies of the given task,
        plus any parent tasks, to serve as context for the agent.
        """
        # Get knowledge related to parent tasks or tasks that this task depends on.
        query = """
        MATCH (t:Task {id: $task_id})
        OPTIONAL MATCH (t)-[:DEPENDS_ON]->(dep:Task)-[:REFERENCES]->(k1:Knowledge)
        OPTIONAL MATCH (t)-[:SUBTASK_OF]->(parent:Task)-[:REFERENCES]->(k2:Knowledge)
        RETURN k1.content, k2.content
        """
        try:
            res = self.graph.query(query, {'task_id': task_id})
            knowledge_list = []
            for record in res.result_set:
                if record[0]:
                    knowledge_list.append(record[0])
                if record[1]:
                    knowledge_list.append(record[1])
            return list(set(knowledge_list)) # deduplicate
        except Exception as e:
            print(f"Error fetching related knowledge for task {task_id}: {e}")
            return []

    def get_graph_visualization_data(self):
        """Helper to fetch all nodes and relationships to summarize graph state."""
        nodes_query = "MATCH (n) RETURN labels(n)[0] as type, properties(n) as props"
        rels_query = "MATCH (a)-[r]->(b) RETURN labels(a)[0] as source_type, properties(a) as source_props, type(r) as rel_type, properties(r) as rel_props, labels(b)[0] as target_type, properties(b) as target_props"
        try:
            nodes_res = self.graph.query(nodes_query)
            rels_res = self.graph.query(rels_query)
            return {
                'nodes': [{'type': r[0], 'properties': r[1]} for r in nodes_res.result_set],
                'relationships': [{
                    'source_type': r[0], 'source': r[1],
                    'type': r[2], 'properties': r[3],
                    'target_type': r[4], 'target': r[5]
                } for r in rels_res.result_set]
            }
        except Exception as e:
            print(f"Error getting visualization data: {e}")
            return {'nodes': [], 'relationships': []}
