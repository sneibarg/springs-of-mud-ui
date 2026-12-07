from enum import Enum


class DisplayMode(str, Enum):
    HUMAN_GRAPHICS = "human_graphics"
    HUMAN_TEXT = "human_text"
    HUMAN_AGENT = "human_agent"
    AGENT_AGENT = "agent_agent"
