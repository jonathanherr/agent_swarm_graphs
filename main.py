import pprint
from blackboard import Blackboard
from agents import ResearcherAgent, CoderAgent, WriterAgent
from controller import BlackboardController

def main():
    print("==================================================")
    print("Welcome to the Blackboard Swarm Demonstration!")
    print("==================================================")

    # 1. Initialize Blackboard and clean previous state
    bb = Blackboard(db_path='blackboard.db')
    print("Clearing previous graph state...")
    bb.clear()

    # 2. Create the agents
    # We use qwen2.5-coder:7b for all agents (fast, ~43 tok/s)
    researcher = ResearcherAgent(model="qwen2.5-coder:7b")
    coder = CoderAgent(model="qwen2.5-coder:7b")
    writer = WriterAgent(model="qwen2.5-coder:7b")

    # 3. Register root task
    root_task_desc = (
        "Design and implement a Python script demonstrating how to connect to FalkorDBLite, "
        "build a graph of a company org chart (CEO -> Manager -> Developer), and run a "
        "Cypher query to list all developers. Then, write a markdown report explaining the "
        "architectural flow of this org chart graph database."
    )
    
    print(f"\nPublishing Root Task to Blackboard:\n'{root_task_desc}'")
    root_task_id = bb.create_task(description=root_task_desc)
    print(f"Root Task created with ID: {root_task_id[:8]}")

    # 4. Instantiate and run the Blackboard Controller
    agents_list = [researcher, coder, writer]
    controller = BlackboardController(blackboard=bb, agents=agents_list)
    
    # Run the coordination loop
    controller.run(max_steps=8)

    # 5. Output final blackboard database status
    print("\n==================================================")
    print("FINAL GRAPH BLACKBOARD STATE:")
    print("==================================================")
    viz_data = bb.get_graph_visualization_data()
    
    print("\n--- NODES REGISTERED ---")
    for idx, node in enumerate(viz_data['nodes']):
        print(f"[{idx+1}] Label: :{node['type']}")
        pprint.pprint(node['properties'], indent=4)
        
    print("\n--- RELATIONSHIPS REGISTERED ---")
    for idx, rel in enumerate(viz_data['relationships']):
        source_name = rel['source'].get('name', rel['source'].get('id', 'Unknown'))
        target_name = rel['target'].get('name', rel['target'].get('id', 'Unknown'))
        print(f"[{idx+1}] ({rel['source_type']} '{source_name[:12]}') -[:{rel['type']}]-> ({rel['target_type']} '{target_name[:12]}')")
        if rel['properties']:
            pprint.pprint(rel['properties'], indent=4)

if __name__ == "__main__":
    main()
