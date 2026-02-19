
import re

def test_extraction(full_output):
    # Clean up the output for parsing (Remove ANSI and Carriage Returns)
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    parseable_output = ansi_escape.sub('', full_output).replace('\r', '')
    
    # Split by Agent headers to isolate blocks
    agent_blocks = re.split(r'Agent:', parseable_output)
    print(f"Total Agent blocks found: {len(agent_blocks)}")
    
    for i, block in enumerate(agent_blocks):
        print(f"\n--- BLOCK {i} ---")
        print(repr(block))
        print(f"--- END BLOCK {i} ---")
    
    def get_final_answer_from_block(role, blocks):
        for block in blocks:
            if role in block and "Final Answer:" in block:
                # Extract everything after "Final Answer:"
                match = re.search(r"Final Answer:(.*?)(?:Task Completed|Agent:|$)", block, re.DOTALL | re.IGNORECASE)
                if match:
                    content = match.group(1).strip()
                    # Clean box characters
                    content = re.sub(r'[│╭╮╰╯─]', '', content)
                    # Filter placeholders
                    if "the final answer to the original input question" in content: continue
                    return content
        return ""

    research = get_final_answer_from_block("Market Research Analyst", agent_blocks)
    leads = get_final_answer_from_block("Lead Generation Specialist", agent_blocks)
    outreach = get_final_answer_from_block("Outreach Specialist", agent_blocks)
    
    print("\n--- RESEARCH ---")
    print(research[:200] + "...")
    
    print("\n--- LEADS ---")
    print(leads[:200] + "...")
    
    print("\n--- OUTREACH ---")
    print(outreach[:200] + "...")

with open("demo_report_AI_in_Healthcare.md", "r", encoding="utf-8") as f:
    content = f.read()

# Extract log section
log_match = re.search(r"<details>.*?```text(.*?)```", content, re.DOTALL)
if log_match:
    test_extraction(log_match.group(1))
else:
    print("Log not found")
