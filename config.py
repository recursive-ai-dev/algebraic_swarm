"""
System configuration constants and settings.
"""

# System settings
SYSTEM_NAME = "Algebraic Swarm Intelligence System (ASIS)"
SYSTEM_VERSION = "1.0.0"

# Rule engine settings
MAX_RULE_ITERATIONS = 100
DEFAULT_RULE_PRIORITY = 50

# Message routing settings
MAX_MESSAGE_QUEUE_SIZE = 10000
DEFAULT_MESSAGE_PRIORITY = 2  # MEDIUM

# Blackboard settings
MAX_BLACKBOARD_ENTRIES = 100000
BLACKBOARD_VERSION_HISTORY_LIMIT = 1000

# Execution settings
MAX_EXECUTION_STEPS = 100
IDLE_THRESHOLD = 5  # Consecutive idle steps before termination
VERBOSITY_LEVEL = 1  # 0=silent, 1=normal, 2=verbose, 3=debug

# Agent settings
AGENT_STEP_TIMEOUT = None  # None = no timeout
AGENT_ERROR_RECOVERY = True

# Domain settings
AVAILABLE_DOMAINS = ["software", "research", "operations"]
DEFAULT_DOMAINS = ["software"]

# Algebraic settings
ENABLE_NORMALIZATION = True
ENABLE_ALGEBRAIC_LAWS = True
SERIALIZE_EXPRESSIONS = True

# Logging settings
LOG_MESSAGES = False
LOG_BLACKBOARD = False
LOG_RULE_APPLICATIONS = False
LOG_AGENT_STATES = False
