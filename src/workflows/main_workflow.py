from crewai import Crew, Process
from src.agents.market_research import MarketResearchCrew
from src.agents.lead_generation import LeadGenerationCrew
from src.agents.outreach import OutreachCrew

def run_workflow(topic: str):
    # Instantiate creators
    research_creator = MarketResearchCrew()
    lead_gen_creator = LeadGenerationCrew()
    outreach_creator = OutreachCrew()

    # Create Agents
    research_agent = research_creator.create_agent()
    lead_gen_agent = lead_gen_creator.create_agent()
    outreach_agent = outreach_creator.create_agent()

    # Create Tasks
    # 1. Research
    research_task = research_creator.create_task(research_agent, topic)
    
    # 2. Lead Generation (depends on research)
    # We pass the research findings as context implicitly or explicitly
    # But CrewAI handles context if tasks are sequential
    lead_gen_task = lead_gen_creator.create_task(lead_gen_agent, f"Leads relevant to '{topic}' and the research findings.")
    lead_gen_task.context = [research_task]
    
    # 3. Outreach (depends on leads and research)
    # The outreach task needs the leads list and the research summary
    outreach_task = outreach_creator.create_task(outreach_agent, "Found leads", "Research Summary")
    outreach_task.context = [lead_gen_task, research_task]

    # Assemble Crew
    crew = Crew(
        agents=[research_agent, lead_gen_agent, outreach_agent],
        tasks=[research_task, lead_gen_task, outreach_task],
        verbose=True,
        process=Process.sequential
    )

    print(f"Starting workflow for topic: {topic}")
    result = crew.kickoff()
    return result

if __name__ == "__main__":
    # Test
    print("Welcome to the AI Agent Workflow!")
    topic = input("Enter the topic for market research and lead gen (e.g., 'AI Agents for Marketing'): ")
    if not topic:
        topic = "AI Agents for Marketing"
    
    result = run_workflow(topic)
    print("\n\n########################")
    print("## WORKFLOW COMPLETE ##")
    print("########################\n")
    print(result)
