from backend.fast_command_lexer import fast_command_lexer
from backend.tools import dispatch_tool, TOOL_DECLARATIONS
from backend.persona import get_friday_instruction, get_friday_instruction_local

def test_fast_lexer_career_goal_queries():
    phrases = [
        "What is my goal?",
        "What is my career goal?",
        "What do you know about my career?",
        "tell me about my career goal",
        "my career goals",
        "என்னோட career பத்தி உனக்கு என்ன தெரியும்",
        "என்னோட career பத்தி அவங்களுக்கு என்ன தெரியும்",
        "என் career பத்தி உனக்கு என்ன தெரியும்",
        "career பத்தி உனக்கு என்ன தெரியும்",
        "என்னோட career goal என்ன",
        "என்னோட லட்சியம் என்ன",
        "you don't know about my career",
        "What I'm asking, what you're replying? I asked about my career. What is my career goal?",
        "open career drawer",
    ]
    for p in phrases:
        res = fast_command_lexer.match(p)
        assert res is not None, f"Failed to match: {p}"
        assert res[0] == "open_career_drawer"
        assert len(res[2]) > 20

def test_tools_get_career_profile():
    # Verify declaration exists
    tool_names = {t["name"] for t in TOOL_DECLARATIONS}
    assert "get_career_profile" in tool_names

    # Test dispatch
    ui_cmd, data = dispatch_tool("get_career_profile", {})
    assert ui_cmd == {"action": "open_career_drawer", "tab": "pipeline"}
    assert data["result"] == "ok"
    assert "career_profile" in data
    assert data["career_profile"]["personal_info"]["name"] == "Bharath K"

def test_persona_includes_career_goals():
    instr = get_friday_instruction("English", "master")
    assert "Australia MATES Scheme" in instr
    assert "Assetnote" in instr
    assert "50-70 LPA" in instr
    assert "TATA Virtual Cyber Security Internship" in instr
    assert "MASTER BHARATH'S VERIFIED CAREER IDENTITY" in instr
    assert "NEVER EVER say: \"Your specific career goals aren't in your recent history, Sir\"" in instr

    local_instr = get_friday_instruction_local("English", "master")
    assert "Australia MATES Scheme" in local_instr
    assert "Assetnote" in local_instr

