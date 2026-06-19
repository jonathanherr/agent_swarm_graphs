import time

class BlackboardController:
    def __init__(self, blackboard, agents):
        """
        blackboard: Blackboard database instance
        agents: list of Agent instances (e.g., CoderAgent, ResearcherAgent)
        """
        self.blackboard = blackboard
        self.agents = {agent.name: agent for agent in agents}

    def register_all_agents(self):
        """Registers all agents and their skills to the FalkorDB blackboard."""
        print("\n--- Registering Agent Swarm ---")
        for agent in self.agents.values():
            agent.register(self.blackboard)
        print("All agents registered successfully.")

    def run_step(self):
        """Runs a single step of the coordination loop."""
        # 1. Fetch pending tasks ready for execution (all dependencies completed)
        pending_tasks = self.blackboard.get_pending_tasks()
        if not pending_tasks:
            return False

        print(f"\n[Controller] Found {len(pending_tasks)} pending tasks ready for execution.")

        for task in pending_tasks:
            task_id = task['id']
            task_desc = task['description']
            print(f"\n--- Coordinating Task: '{task_desc}' (ID: {task_id[:8]}) ---")

            # Fetch related knowledge context from completed dependencies or parent tasks
            context = self.blackboard.get_related_knowledge(task_id)
            if context:
                print(f"[Controller] Injecting {len(context)} items of related context/knowledge.")

            # 2. Collect bids from all agents
            bids_posted = 0
            for agent_name, agent in self.agents.items():
                print(f"[Controller] Requesting self-evaluation from {agent_name}...")
                capable, confidence, reason = agent.evaluate_task(task_desc, context)
                if capable:
                    print(f"  -> {agent_name} BID: Confidence={confidence:.2f}, Rationale='{reason}'")
                    self.blackboard.post_bid(agent_name, task_id, confidence, reason)
                    bids_posted += 1
                else:
                    print(f"  x- {agent_name} DECLINED: '{reason}'")

            # 3. Read bids and assign the task to the best agent
            bids = self.blackboard.get_bids_for_task(task_id)
            if not bids:
                print(f"[Controller] WARNING: No agents bid on task '{task_desc}'. Marking task as FAILED.")
                self.blackboard.fail_task(task_id, "No bids received from agents.")
                continue

            # Sort bids by confidence descending
            bids.sort(key=lambda x: x['confidence'], reverse=True)
            best_bid = bids[0]
            assigned_agent_name = best_bid['agent_name']

            print(f"[Controller] ==> Assigning task to {assigned_agent_name} (Confidence: {best_bid['confidence']:.2f})")
            self.blackboard.assign_task(assigned_agent_name, task_id)

            # 4. Execute the task
            assigned_agent = self.agents[assigned_agent_name]
            result, new_knowledge, new_subtasks = assigned_agent.execute(task_desc, context)

            # 5. Complete task and write updates
            print(f"[Controller] Task completed by {assigned_agent_name}.")
            self.blackboard.complete_task(task_id, result)

            # Save any new knowledge discovered
            for fact in new_knowledge:
                print(f"  [*] Knowledge Discovered: '{fact}'")
                self.blackboard.add_knowledge(assigned_agent_name, task_id, fact)

            # Create subtasks if proposed
            for subtask_desc in new_subtasks:
                print(f"  [+] Creating Subtask: '{subtask_desc}' (Depends on: {task_id[:8]})")
                self.blackboard.create_task(
                    description=subtask_desc,
                    dependency_ids=[task_id]
                )

        return True

    def run(self, max_steps=10):
        """Runs the coordination loop until completion or max_steps is reached."""
        print("Starting Blackboard Controller Loop...")
        self.register_all_agents()

        step = 0
        while step < max_steps:
            step += 1
            print(f"\n=================== STEP {step} ===================")
            active = self.run_step()
            
            if not active:
                # Check if there are any pending tasks at all in the database
                # If there are none, we have finished.
                pending_query = "MATCH (t:Task {status: 'PENDING'}) RETURN count(t)"
                assigned_query = "MATCH (t:Task {status: 'ASSIGNED'}) RETURN count(t)"
                try:
                    p_res = self.blackboard.graph.query(pending_query)
                    a_res = self.blackboard.graph.query(assigned_query)
                    pending_count = p_res.result_set[0][0]
                    assigned_count = a_res.result_set[0][0]
                    
                    if pending_count == 0 and assigned_count == 0:
                        print("\n[Controller] Success: All tasks on the blackboard completed successfully!")
                        break
                    else:
                        print(f"\n[Controller] Idle: {pending_count} pending tasks are currently blocked by dependencies.")
                        break
                except Exception as e:
                    print(f"Error checking remaining work: {e}")
                    break
            
            time.sleep(1)

        print("\nBlackboard Controller Loop ended.")
