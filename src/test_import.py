try:
    import crewai_tools
    print(f"Imported crewai_tools from {crewai_tools.__file__}")
    print(f"Dir: {dir(crewai_tools)}")
except Exception as e:
    print(f"Error: {e}")
