"""
Query processing - NEW for the final project.

Course module: 12. Guidance notebook class: ConversationalInterface.
Requirements: handle multi-part questions and keep conversation context.
"""

from src.conversation.intent_classifier import IntentClassifier
from src.conversation.response_generator import ResponseGenerator
from src.utils.logger import get_logger

logger = get_logger(__name__)


class ConversationContext:
    """Remembers the last few turns so follow-ups like "what about last month?" work."""

    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self.history = []          # list of {"query", "intent", "entities", "results"}
        self.last_entities = {}    # parameters carried into the next question

    def add_turn(self, query, intent, entities, results):
        self.history.append({"query": query, "intent": intent,
                             "entities": entities, "results": results})
        self.history = self.history[-self.max_turns:]
        self.last_entities = {**self.last_entities, **entities}

    def reset(self):
        self.history, self.last_entities = [], {}


class QueryProcessor:
    """Main entry point for natural-language questions to NewsBot."""

    def __init__(self, newsbot_system=None):
        self.newsbot = newsbot_system
        self.intents = IntentClassifier()
        self.responder = ResponseGenerator()
        self.context = ConversationContext()

    def process_query(self, query: str) -> str:
        """TODO: The full loop:
            1. intent = self.intents.classify_intent(query)
            2. entities = self.intents.extract_query_entities(query)
            3. if it looks like a follow-up (few entities, words like "what about"),
               fill gaps from self.context.last_entities
            4. run the matching NewsBot action (search, summarize, analyze, compare...)
            5. self.context.add_turn(...)
            6. return self.responder.generate_response(results, intent, entities)
        Wrap step 4 in try/except so one failure returns a friendly message.
        """
        raise NotImplementedError("TODO: query processing")

    def split_multi_part(self, query: str) -> list:
        """TODO: Split "Summarize tech news and compare it with business" into parts."""
        raise NotImplementedError("TODO: multi-part questions")
