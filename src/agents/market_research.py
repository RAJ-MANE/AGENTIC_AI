from crewai import Agent, Task, Crew
from src.llm_factory import get_llm
from src.tools.reddit_tool import search_reddit
from src.config import config

from src.tools.news_tool import search_news

class MarketResearchCrew:
    def __init__(self):
        pass

    def create_agent(self):
        return Agent(
            role='Senior Market Strategy Consultant',
            goal='Provide deep-dive market intelligence including SWOT analysis and strategic entry points',
            backstory="""You are a world-class market strategist. You don't just find news; 
            you synthesize data into actionable intelligence. You are known for spotting 
            hidden opportunities and risks that others miss. Your reports are used by 
            C-suite executives to make multi-million dollar decisions.""",
            verbose=True,
            allow_delegation=False,
            tools=[search_reddit, search_news],
            llm=get_llm(),
            step_callback=None # Ensure no extra chatter
        )

    def create_task(self, agent, topic):
        return Task(
            description=f"""Conduct a strategic landscape analysis on the industry of '{topic}'.
            
            OBJECTIVE: Gather and synthesize public business intelligence.
            
            1. DATA POINTS:
               - Market Trends: Recent developments from news sources.
               - Consumer Voice: General sentiment from public forums (e.g., Reddit).
            
            2. ANALYSIS:
               - Provide a SWOT analysis (Strengths, Weaknesses, Opportunities, Threats) for companies operating in this sector.
               - Identify 3 strategic areas for future growth.
            
            3. OUTPUT:
               - A clean, executive-style summary.
               - Focus ONLY on public market data. Do not search for or include personal information.
            
            No conversational preamble.""",
            agent=agent,
            expected_output="A structured summary including SWOT analysis and 3 growth areas."
        )

    def run(self, topic):
        agent = self.create_agent()
        task = self.create_task(agent, topic)
        crew = Crew(
            agents=[agent],
            tasks=[task],
            verbose=True
        )
        result = crew.kickoff()
        return result

if __name__ == "__main__":
    # Test the agent
    print("Starting Market Research Agent...")
    research_crew = MarketResearchCrew()
    # Note: This will fail if API keys are not set in .env
    # result = research_crew.run("AI Cold Outreach")
    # print(result)
