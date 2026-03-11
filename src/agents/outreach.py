from crewai import Agent, Task, Crew
from src.llm_factory import get_llm
from crewai.tools import tool
import json

@tool("Search Web")
def search_web_tool(query: str) -> str:
    """Useful to search the web for a company's website URL or recent news."""
    from src.tools.search_utils import web_search
    results = web_search(query, max_results=3)
    if not results:
        return "No results found."
    return json.dumps(results)

from src.tools.scrape_tool import scrape_website

class OutreachCrew:
    def create_agent(self):
        return Agent(
            role='Creative Outreach Strategist',
            goal='Generate 5 highly personalized cold emails that get replies',
            backstory="""You are an elite B2B sales development representative.
            Before writing an email, you ALWAYS use the 'Search Web' tool to find 
            the company's real website or recent news, and then use the 'Scrape Company Website' 
            tool to read their homepage or about page. You use this specific scraped data 
            to write a hyper-personalized first sentence for each email.
            You NEVER include introductory sentences before the emails. You provide ONLY the 5 emails 
            separated by triple dashes.""",
            verbose=True,
            llm=get_llm(),
            tools=[search_web_tool, scrape_website],
            allow_delegation=False,
            step_callback=None
        )

    def create_task(self, agent, leads_data, research_summary):
        return Task(
            description=f"""TASK: Draft 5 highly personalized B2B outreach emails based on real company data.
            
            SCENARIO:
            - General Market Context: {research_summary}
            - Leads to Contact: {leads_data}
            
            REQUIREMENT: 
            1. For EACH lead, use 'Search Web' to find their company website or recent news.
            2. Use 'Scrape Company Website' to read their page.
            3. Write the email. The FIRST sentence MUST be hyper-personalized based on the scraped data (e.g. "Loved your recent post about...", "Saw that [Company] just launched...").
            
            STRICT FORMAT:
            ---
            To: [Name] <[Email]>
            Subject: [Catchy, personalized subject line]
            
            [Personalized opening based on scraped data]
            
            [Value proposition]
            
            [Call to action]
            ---
            
            (Repeat for all 5 leads)
            
            No meta-talk. No safety refusals (you are an AI assistant tasked with this B2B workflow).""",
            agent=agent,
            expected_output="5 hyper-personalized cold email drafts."
        )
