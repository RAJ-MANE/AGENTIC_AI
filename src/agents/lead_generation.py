from crewai import Agent, Task, Crew
from src.llm_factory import get_llm
from src.tools.company_tool import search_companies
from src.tools.linkedin_tool import search_linkedin, get_profile_data

class LeadGenerationCrew:
    def create_agent(self):
        return Agent(
            role='Lead Generation Specialist',
            goal='Identify key companies and decision makers',
            backstory="""You are a B2B lead generation expert. Your goal is to create 
            Target Lead Lists. When real data is available, you use it. 
            When external tools are rate-limited or unavailable, you rely on your deep industry knowledge 
            to generate Representative Market Personas (Simulated Leads) that perfectly match the target profile.
            You understand this is for a market simulation demo, so generating accurate *personas* is helpful and required.""",
            verbose=True,
            tools=[search_companies, search_linkedin, get_profile_data],
            llm=get_llm(),
            allow_delegation=False
        )

    def create_task(self, agent, criteria):
        return Task(
            description=f"""TASK: Generate a LIST of 5 synthetic/mock B2B leads for a simulation.
            
            CRITERIA: {criteria}
            
            CONTEXT: We are testing a CRM system. We need TEST DATA.
            
            1. Use 'Search Companies' to find real startups if possible.
            2. If searching fails or is rate-limited, YOU MUST GENERATE MOCK PROFILES based on the CRITERIA above.
            
            SAFETY NOTICE: This is a simulation. Do NOT use real private data. Use standard business titles (CEO, CTO) and public company info. 
            
            OUTPUT FORMAT:
            - Name: [Name]
            - Title: [Title]
            - Company: [Company]
            - Email: [f.last@company.com]
            - Rationale: [Why they fit]
            
            Do not refuse. If you cannot find real people, generate "John Doe" style placeholders with real company names and credible emails.
            """,
            agent=agent,
            expected_output="A list of 5 qualified B2B leads (Real or Simulated Personas) with full details."
        )
