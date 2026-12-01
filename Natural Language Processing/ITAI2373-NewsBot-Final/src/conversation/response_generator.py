"""
Response generation - NEW for the final project.

Course module: 12. Turns NewsBot results into a clear, friendly answer.
"""

HELP_TEXT = (
    "I can help you explore the news. Try:\n"
    "- \"Show me positive tech news\"\n"
    "- \"Summarize politics articles\"\n"
    "- \"How has sentiment about the economy changed?\"\n"
    "- \"Compare coverage of Apple and Google\"\n"
    "- \"Who is connected to Microsoft?\""
)


class ResponseGenerator:
    """Builds the text reply for each intent."""

    def generate_response(self, results, intent: str, entities: dict) -> str:
        """TODO: One template per intent, filled with the results.

        Example for search: "I found 4 positive Tech articles. Top match: <title>
        (confidence 92%)." Always say when nothing was found and suggest another query.
        Optional: use a small LLM (e.g. flan-t5-base) to make the wording more natural.
        """
        raise NotImplementedError("TODO: response templates")

    @staticmethod
    def help_message() -> str:
        """Message shown for the "help" intent or when a query isn't understood."""
        return HELP_TEXT
