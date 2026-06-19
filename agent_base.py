import json
import ollama

class BaseAgent:
    def __init__(self, name, description, skills, system_prompt, model="qwen3.6:27b", tools=None):
        """
        name: unique identifier for the agent (e.g. 'ResearcherAgent')
        description: capability description
        skills: list of dicts: [{'name': 'skill_name', 'description': 'skill_desc'}]
        system_prompt: instructions for the LLM when executing
        model: ollama model name to use
        tools: list of callable tools (optional)
        """
        self.name = name
        self.description = description
        self.skills = skills
        self.system_prompt = system_prompt
        self.model = model
        self.tools = tools or []
        self.client = ollama.Client(host="http://localhost:11434")

    def register(self, blackboard):
        """Registers the agent and its skills to the FalkorDB blackboard."""
        print(f"Registering agent {self.name} with skills: {[s['name'] for s in self.skills]}...")
        return blackboard.register_agent(
            name=self.name,
            description=self.description,
            model=self.model,
            skills=self.skills
        )

    def evaluate_task(self, task_desc, related_knowledge=None):
        """
        Evaluate if the agent is capable of executing the task.
        Returns: (capable: bool, confidence: float, reason: str)
        """
        knowledge_str = "\n".join([f"- {k}" for k in related_knowledge]) if related_knowledge else "None"
        
        prompt = f"""You are an AI agent in a swarm.
Your name: {self.name}
Your description: {self.description}
Your skills: {json.dumps(self.skills, indent=2)}

You are evaluating the following task to decide if you are capable of performing it:
Task Description: "{task_desc}"

Related Knowledge/Context:
{knowledge_str}

Evaluate if you have the necessary skills and capability to complete this task. 
Respond ONLY with a valid JSON object in the following format:
{{
  "capable": true or false,
  "confidence": a number between 0.0 and 1.0 representing your confidence,
  "reason": "a brief explanation of your self-assessment and proposed high-level strategy"
}}
Do not include any other text, markdown formatting (like ```json), or chatter. Just the JSON object.
"""
        try:
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                options={"temperature": 0.1} # low temperature for structural evaluation
            )
            
            # Clean response text in case the model included markdown code blocks
            text = response['response'].strip()
            if text.startswith("```json"):
                text = text[7:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()
            
            data = json.loads(text)
            capable = bool(data.get("capable", False))
            confidence = float(data.get("confidence", 0.0))
            reason = str(data.get("reason", "No reason provided."))
            return capable, confidence, reason
        except Exception as e:
            print(f"[{self.name}] Error during task evaluation: {e}. Raw response: {response['response'] if 'response' in locals() else 'None'}")
            return False, 0.0, f"Error: {e}"

    def execute(self, task_desc, related_knowledge=None):
        """
        Executes the task.
        Returns: (result: str, new_knowledge: list[str], new_subtasks: list[str])
        """
        knowledge_str = "\n".join([f"- {k}" for k in related_knowledge]) if related_knowledge else "None"
        
        prompt = f"""You are {self.name}, a specialized agent in a swarm.
Your description: {self.description}
Your specific instructions/prompt:
{self.system_prompt}

You have been assigned the following task to execute:
Task: "{task_desc}"

Here is the related knowledge gathered by the swarm so far:
{knowledge_str}

Please perform the task and write a detailed response.
If during execution you discover or verify new facts that should be registered as shared knowledge, output them clearly at the bottom under a header "SHARED KNOWLEDGE:" with one bullet point per fact.
If you need to delegate parts of this task as subtasks to other agents in the swarm, list them clearly at the bottom under a header "SUBTASKS:" with one bullet point per subtask description.

Example output format at the bottom:
... your detailed final response ...

SHARED KNOWLEDGE:
- FalkorDB supports openCypher queries via redis socket protocol.
- Ollama running locally can serve Qwen models efficiently.

SUBTASKS:
- Write a Python script implementing the blackboard controller.
- Verify connection details between FalkorDB and Ollama.
"""
        try:
            print(f"[{self.name}] Executing task: {task_desc[:60]}...")
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                options={"temperature": 0.5}
            )
            output = response['response']
            
            # Parse output for SHARED KNOWLEDGE and SUBTASKS
            result, new_knowledge, new_subtasks = self._parse_output(output)
            return result, new_knowledge, new_subtasks
        except Exception as e:
            print(f"[{self.name}] Error during execution: {e}")
            return f"Execution failed: {e}", [], []

    def _parse_output(self, output):
        """Parses output text to extract knowledge and subtasks."""
        lines = output.split('\n')
        result_lines = []
        new_knowledge = []
        new_subtasks = []
        
        mode = "result" # Can be: "result", "knowledge", "subtasks"
        
        for line in lines:
            stripped = line.strip()
            if stripped == "SHARED KNOWLEDGE:":
                mode = "knowledge"
                continue
            elif stripped == "SUBTASKS:":
                mode = "subtasks"
                continue
            
            if mode == "result":
                result_lines.append(line)
            elif mode == "knowledge":
                if stripped.startswith("- "):
                    new_knowledge.append(stripped[2:])
                elif stripped.startswith("* "):
                    new_knowledge.append(stripped[2:])
                elif stripped:
                    new_knowledge.append(stripped)
            elif mode == "subtasks":
                if stripped.startswith("- "):
                    new_subtasks.append(stripped[2:])
                elif stripped.startswith("* "):
                    new_subtasks.append(stripped[2:])
                elif stripped:
                    new_subtasks.append(stripped)
                    
        result = "\n".join(result_lines).strip()
        return result, new_knowledge, new_subtasks
