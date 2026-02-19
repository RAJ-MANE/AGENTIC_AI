from src.agents.market_research import MarketResearchCrew
from src.agents.lead_generation import LeadGenerationCrew
from src.agents.outreach import OutreachCrew

def test_agents():
    print("Testing MarketResearchCrew...")
    mr = MarketResearchCrew()
    mr_agent = mr.create_agent()
    print("MarketResearchCrew Agent created successfully.")

    print("\nTesting LeadGenerationCrew...")
    lg = LeadGenerationCrew()
    lg_agent = lg.create_agent()
    print("LeadGenerationCrew Agent created successfully.")

    print("\nTesting OutreachCrew...")
    oc = OutreachCrew()
    oc_agent = oc.create_agent()
    print("OutreachCrew Agent created successfully.")

if __name__ == "__main__":
    try:
        test_agents()
        print("\nAll agents created successfully!")
    except Exception as e:
        print(f"\nError creating agents: {e}")
        import traceback
        traceback.print_exc()
