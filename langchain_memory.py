import re
from datetime import datetime
from typing import List, Dict

class LangChainConversationMemory:
    """Simplified conversation memory system with user name storage."""
    
    def __init__(self, max_history=10):
        self.max_history = max_history
        self.conversation_history = []
        self.current_topics = set()
        self.user_name = None  # Store user's name
        
    def add_interaction(self, user_message: str, assistant_response: str, tool_used: str = None):
        topics = self._extract_topics(user_message + " " + assistant_response)
        self.current_topics.update(topics)
        
        # Auto-detect name from user message if not already set
        if not self.user_name and user_message:
            name_match = re.search(r'my name is (\w+)', user_message.lower())
            if name_match:
                self.user_name = name_match.group(1).title()
        
        interaction = {
            'timestamp': datetime.now().isoformat(),
            'user_message': user_message,
            'assistant_response': assistant_response,
            'tool_used': tool_used,
            'topics': list(topics)
        }
        self.conversation_history.append(interaction)
        if len(self.conversation_history) > self.max_history:
            self.conversation_history.pop(0)
    
    def _extract_topics(self, text: str) -> set:
        topics = set()
        topic_patterns = {
            'programming': ['java', 'python', 'javascript', 'c++', 'programming', 'code'],
            'ai': ['ai', 'artificial intelligence', 'machine learning'],
            'weather': ['weather', 'temperature', 'forecast'],
            'news': ['news', 'headlines', 'current events'],
            'email': ['email', 'send email', 'gmail'],
            'image': ['image', 'picture', 'photo'],
        }
        text_lower = text.lower()
        for topic, keywords in topic_patterns.items():
            if any(keyword in text_lower for keyword in keywords):
                topics.add(topic)
        return topics
    
    def get_conversation_context(self) -> str:
        if not self.conversation_history:
            return "No previous conversation."
        context = "=== CONVERSATION HISTORY ===\n"
        
        # Add user name to context if known
        if self.user_name:
            context += f"IMPORTANT: The user's name is {self.user_name}. Always address them by name in your responses.\n"
        
        for i, interaction in enumerate(self.conversation_history[-3:], 1):
            context += f"Exchange {i}:\n  User: {interaction['user_message']}\n"
            preview = interaction['assistant_response'][:150] + "..." if len(interaction['assistant_response']) > 150 else interaction['assistant_response']
            context += f"  Assistant: {preview}\n"
            if interaction['tool_used']:
                context += f"  Tool Used: {interaction['tool_used']}\n"
            context += "\n"
        return context
    
    def is_follow_up_question(self, current_message: str) -> bool:
        if len(self.conversation_history) < 1:
            return False
        last = self.conversation_history[-1]
        last_user = last['user_message'].lower()
        current = current_message.lower()
        indicators = ['it', 'that', 'this', 'how about', 'what about', 'more about']
        has_indicator = any(ind in current for ind in indicators)
        last_topics = set(last.get('topics', []))
        current_topics = self._extract_topics(current_message)
        topics_related = len(last_topics.intersection(current_topics)) > 0
        return has_indicator or topics_related
    
    def clear_memory(self):
        self.conversation_history.clear()
        self.current_topics.clear()
        # Keep user name for better UX across clears
        # self.user_name = None  # Uncomment if you want to clear name too
    
    def get_conversation_summary(self) -> str:
        total = len(self.conversation_history)
        topics = list(self.current_topics)
        name_info = f"\n- User name: {self.user_name if self.user_name else 'Not provided'}"
        return f"Conversation Summary:\n- Total interactions: {total}\n- Recent topics: {', '.join(topics) if topics else 'None'}\n- Memory usage: {total}/{self.max_history}{name_info}"
    
    # ========== NAME MEMORY METHODS ==========
    
    def set_user_name(self, name: str) -> None:
        """Store the user's name in memory."""
        self.user_name = name.strip().title()
    
    def get_user_name(self) -> str:
        """Retrieve the user's name from memory."""
        return self.user_name
    
    def has_user_name(self) -> bool:
        """Check if we know the user's name."""
        return self.user_name is not None and len(self.user_name) > 0