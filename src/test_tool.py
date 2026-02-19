from src.agents.market_research import MarketResearchCrew
try:
    print("Creating creator...")
    creator = MarketResearchCrew()
    print("Creating agent...")
    agent = creator.create_agent()
    print("Agent created successfully.")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
