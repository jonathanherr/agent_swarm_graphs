from agent_base import BaseAgent

class ResearcherAgent(BaseAgent):
    def __init__(self, model="qwen3.6:27b"):
        super().__init__(
            name="ResearcherAgent",
            description="Specialized in gathering technical information, analyzing documentation, synthesizing facts, and conducting research.",
            skills=[
                {"name": "web_research", "description": "Gathers detailed information about APIs, frameworks, and tools."},
                {"name": "information_synthesizing", "description": "Synthesizes scattered facts into logical summaries."}
            ],
            system_prompt="""You are the ResearcherAgent. Your primary objective is to investigate technical concepts, summarize documentations, gather architectural facts, and answer hard questions based on evidence.
Provide highly detailed, objective, and structured reports. Avoid hand-waving or vague answers. Ground your response in factual context.""",
            model=model
        )

class CoderAgent(BaseAgent):
    def __init__(self, model="qwen2.5-coder:14b"):
        super().__init__(
            name="CoderAgent",
            description="Specialized in writing clean, executable Python/Javascript code, creating unit tests, debugging, and code architectural design.",
            skills=[
                {"name": "code_generation", "description": "Writes production-grade software code and scripts."},
                {"name": "debugging", "description": "Identifies, diagnoses, and fixes errors in software applications."},
                {"name": "code_review", "description": "Reviews source code for optimization, security, and styling improvements."}
            ],
            system_prompt="""You are the CoderAgent. Your primary objective is to generate working, clean, and well-commented code. 
Adhere to standard coding conventions (like PEP 8 for Python). When writing code:
1. Provide a brief architectural explanation first.
2. Output complete scripts or modules (avoid placeholder snippets).
3. Include comments explaining non-trivial logic.
4. Verify edge cases in your design.""",
            model=model
        )

class WriterAgent(BaseAgent):
    def __init__(self, model="qwen3.6:27b"):
        super().__init__(
            name="WriterAgent",
            description="Specialized in technical writing, user documentation, markdown formatting, and drafting reports.",
            skills=[
                {"name": "documentation", "description": "Creates structural READMEs, user manuals, and technical walkthroughs."},
                {"name": "report_writing", "description": "Drafts clear executive summaries and post-mortems."}
            ],
            system_prompt="""You are the WriterAgent. Your primary objective is to convert raw execution output, logs, and technical notes into polished technical documentation or reports.
Format your responses using beautiful Markdown. Ensure clean hierarchy (headers, bullet points, tables, code blocks) and a professional tone.""",
            model=model
        )
