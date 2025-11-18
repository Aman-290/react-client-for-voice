import os
from typing import List, Dict, Optional
from mem0 import Memory
import logging

logger = logging.getLogger("memory_manager")

class MemoryManager:
    """
    Manages persistent memory across sessions using Mem0.
    """
    
    def __init__(self):
        """Initialize Mem0 with configuration"""
        try:
            # Configuration with cloud Qdrant
            config = {
                "llm": {
                    "provider": "gemini",
                    "config": {
                        "model": "gemini-1.5-flash",
                    }
                },
                "vector_store": {
                    "provider": "qdrant",
                    "config": {
                        "url": os.getenv("QDRANT_URL"),
                        "api_key": os.getenv("QDRANT_API_KEY"),
                    }
                }
            }
            self.memory = Memory.from_config(config)
            logger.info("Memory manager initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize memory manager: {e}")
            try:
                # Fallback to cloud Qdrant with basic config
                config = {
                    "vector_store": {
                        "provider": "qdrant",
                        "config": {
                            "url": os.getenv("QDRANT_URL"),
                            "api_key": os.getenv("QDRANT_API_KEY"),
                        }
                    }
                }
                self.memory = Memory.from_config(config)
                logger.info("Using cloud Qdrant fallback")
            except Exception as e2:
                logger.error(f"Cloud Qdrant fallback also failed: {e2}")
                self.memory = None
                logger.warning("Memory functionality disabled")
    
    def add_message(self, user_id: str, role: str, content: str, metadata: Optional[Dict] = None) -> None:
        """
        Add a message to user's memory.
        """
        if self.memory is None:
            logger.debug("Memory functionality disabled, skipping message addition")
            return
            
        try:
            # Create a simple text representation
            if role == "user":
                message_text = f"User said: {content}"
            else:
                message_text = f"Assistant said: {content}"
            
            self.memory.add(
                text=message_text,
                user_id=user_id,
                metadata={"role": role, **(metadata or {})}
            )
            logger.info(f"Added {role} message to memory for user {user_id}")
        except Exception as e:
            logger.error(f"Error adding message to memory: {e}")
    
    def get_conversation_context(self, user_id: str) -> str:
        """
        Retrieve conversation context for the user.
        """
        if self.memory is None:
            logger.debug("Memory functionality disabled, returning empty context")
            return "No previous conversation history."
            
        try:
            # Get all memories for this user
            memories = self.memory.get_all(user_id=user_id)
            
            if not memories:
                return "No previous conversation history."
            
            # Format the memories as conversation context
            context_lines = ["Previous conversation history:"]
            
            for memory in memories[-10:]:  # Get last 10 memories
                # Handle different memory formats
                if hasattr(memory, 'text'):
                    memory_text = memory.text
                elif isinstance(memory, dict) and 'text' in memory:
                    memory_text = memory['text']
                else:
                    memory_text = str(memory)
                
                context_lines.append(f"- {memory_text}")
            
            context = "\n".join(context_lines)
            logger.info(f"Retrieved {len(memories)} memories for user {user_id}")
            return context
            
        except Exception as e:
            logger.error(f"Error retrieving conversation context: {e}")
            return "Unable to retrieve conversation history."
    
    def get_all_memories(self, user_id: str) -> List:
        """
        Get all memories for a user.
        """
        if self.memory is None:
            logger.debug("Memory functionality disabled, returning empty list")
            return []
            
        try:
            memories = self.memory.get_all(user_id=user_id)
            return memories
        except Exception as e:
            logger.error(f"Error getting all memories: {e}")
            return []
    
    def clear_user_memory(self, user_id: str) -> bool:
        """
        Clear all memories for a specific user.
        """
        if self.memory is None:
            logger.debug("Memory functionality disabled, cannot clear memories")
            return False
            
        try:
            self.memory.delete_all(user_id=user_id)
            logger.info(f"Cleared all memories for user {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error clearing memories: {e}")
            return False