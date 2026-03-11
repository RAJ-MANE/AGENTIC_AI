from crewai import Agent, Task, Crew
from src.llm_factory import get_llm
from pydantic import BaseModel, Field
from typing import List
import json

class LeadScoreResponse(BaseModel):
    scores: List[int] = Field(description="A list of integer scores from 1 to 100 corresponding to the input leads in the exact same order.")

class EvaluationCrew:
    def create_agent(self):
        return Agent(
            role='Senior Lead Qualification Specialist',
            goal='Evaluate and score a list of B2B leads based on an Ideal Customer Profile (ICP)',
            backstory="""You are a veteran sales operations manager who excels at qualifying leads.
            You assign a quantitative score from 1 to 100 for each lead. A score of 100 means a perfect match 
            (e.g., C-level executive at a perfectly matched company). A score below 50 means low relevance.
            You must output ONLY valid JSON format matching the requested schema. No conversational text.""",
            verbose=True,
            llm=get_llm(),
            allow_delegation=False,
            step_callback=None
        )

    def create_task(self, agent, leads_data, criteria):
        return Task(
            description=f"""TASK: Score a list of generated B2B leads based on the target criteria.
            
            TARGET SEARCH CRITERIA (ICP): {criteria}
            
            LEADS TO EVALUATE:
            {leads_data}
            
            REQUIREMENT: 
            Assign a score from 1 to 100 to each lead based on how well their Job Title and Company align with the target criteria.
            Higher scores for decision-makers (CEO, VP, Director) and highly relevant companies.
            
            OUTPUT FORMAT:
            You must output a JSON object with a single key "scores" containing a list of integers.
            The list must have exactly the same number of elements as the leads provided, in the exact same order.
            Example: {{"scores": [85, 92, 45, 78, 60]}}
            
            Do not include any markdown formatting, backticks, or conversational text. Output raw JSON only.
            """,
            agent=agent,
            expected_output="A raw JSON object with a list of integer scores."
        )

def score_leads(leads, criteria):
    if not leads:
        return []
    
    # Format leads for the prompt
    leads_text = ""
    for i, lead in enumerate(leads, 1):
        leads_text += f"{i}. {lead.get('Name', 'Unknown')} — {lead.get('Title', 'Unknown')} at {lead.get('Company', 'Unknown')}\n"
        
    try:
        crew_creator = EvaluationCrew()
        agent = crew_creator.create_agent()
        task = crew_creator.create_task(agent, leads_text, criteria)
        
        crew = Crew(agents=[agent], tasks=[task], verbose=True)
        result = crew.kickoff()
        result_text = str(result).strip()
        
        # Parse output
        if result_text.startswith("```json"):
            result_text = result_text[7:]
        if result_text.endswith("```"):
            result_text = result_text[:-3]
            
        data = json.loads(result_text.strip())
        scores = data.get("scores", [])
        
        # Match lengths
        if len(scores) < len(leads):
            scores.extend([50] * (len(leads) - len(scores)))
        elif len(scores) > len(leads):
            scores = scores[:len(leads)]
            
        return scores
    except Exception as e:
        print(f"Scoring error: {e}")
        # Default to neutral score 50 if it fails
        return [50] * len(leads)
