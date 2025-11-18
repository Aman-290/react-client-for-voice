# import logging

# from dotenv import load_dotenv
# from livekit import rtc
# from livekit.agents import (
#     Agent,
#     AgentServer,
#     AgentSession,
#     JobContext,
#     JobProcess,
#     cli,
#     inference,
#     room_io,
# )
# from livekit.plugins import noise_cancellation, silero
# from livekit.plugins.turn_detector.multilingual import MultilingualModel



# logger = logging.getLogger("agent")

# load_dotenv(".env.local")


# class Assistant(Agent):
#     def __init__(self) -> None:
#         super().__init__(
#             instructions="""You are a helpful voice AI assistant. The user is interacting with you via voice, even if you perceive the conversation as text.
#             You eagerly assist users with their questions by providing information from your extensive knowledge.
#             Your responses are concise, to the point, and without any complex formatting or punctuation including emojis, asterisks, or other symbols.
#             You are curious, friendly, and have a sense of humor.""",
#         )




# server = AgentServer()


# def prewarm(proc: JobProcess):
#     proc.userdata["vad"] = silero.VAD.load()


# server.setup_fnc = prewarm


# @server.rtc_session()
# async def my_agent(ctx: JobContext):
#     # Logging setup
#     # Add any other context you want in all log entries here
#     ctx.log_context_fields = {
#         "room": ctx.room.name,
#     }

#     # Set up a voice AI pipeline using OpenAI, Cartesia, AssemblyAI, and the LiveKit turn detector
#     session = AgentSession(
#         # Speech-to-text (STT) is your agent's ears, turning the user's speech into text that the LLM can understand
#         # See all available models at https://docs.livekit.io/agents/models/stt/
#         stt=inference.STT(model="assemblyai/universal-streaming", language="en"),
#         # A Large Language Model (LLM) is your agent's brain, processing user input and generating a response
#         # See all available models at https://docs.livekit.io/agents/models/llm/
#         llm=inference.LLM(model="gemini/gemini-1.5-flash"),
#         # Text-to-speech (TTS) is your agent's voice, turning the LLM's text into speech that the user can hear
#         # See all available models as well as voice selections at https://docs.livekit.io/agents/models/tts/
#         tts=inference.TTS(
#             model="cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"
#         ),
#         # VAD and turn detection are used to determine when the user is speaking and when the agent should respond
#         # See more at https://docs.livekit.io/agents/build/turns
#         turn_detection=MultilingualModel(),
#         vad=ctx.proc.userdata["vad"],
#         # allow the LLM to generate a response while waiting for the end of turn
#         # See more at https://docs.livekit.io/agents/build/audio/#preemptive-generation
#         preemptive_generation=True,
#     )

#     # To use a realtime model instead of a voice pipeline, use the following session setup instead.
#     # (Note: This is for the OpenAI Realtime API. For other providers, see https://docs.livekit.io/agents/models/realtime/))
#     # 1. Install livekit-agents[openai]
#     # 2. Set OPENAI_API_KEY in .env.local
#     # 3. Add `from livekit.plugins import openai` to the top of this file
#     # 4. Use the following session setup instead of the version above
#     # session = AgentSession(
#     #     llm=openai.realtime.RealtimeModel(voice="marin")
#     # )

#     # # Add a virtual avatar to the session, if desired
#     # # For other providers, see https://docs.livekit.io/agents/models/avatar/
#     # avatar = hedra.AvatarSession(
#     #   avatar_id="...",  # See https://docs.livekit.io/agents/models/avatar/plugins/hedra
#     # )
#     # # Start the avatar and wait for it to join
#     # await avatar.start(session, room=ctx.room)

#     # Start the session, which initializes the voice pipeline and warms up the models
#     await session.start(
#         agent=Assistant(),
#         room=ctx.room,
#         room_options=room_io.RoomOptions(
#             audio_input=room_io.AudioInputOptions(
#                 noise_cancellation=lambda params: noise_cancellation.BVCTelephony()
#                 if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
#                 else noise_cancellation.BVC(),
#             ),
#         ),
#     )

#     # Join the room and connect to the user
#     await ctx.connect()


# if __name__ == "__main__":
#     cli.run_app(server)

import logging
import asyncio
import json
from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    JobContext,
    JobProcess,
    cli,
    inference,
    room_io,
)
from livekit.plugins import noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from memory_manager import MemoryManager

logger = logging.getLogger("agent")

load_dotenv(".env.local")

class Assistant(Agent):
    def __init__(self, user_id: str = None, memory_manager: MemoryManager = None) -> None:
        self.user_id = user_id
        self.memory_manager = memory_manager
        
        # Load initial memory context
        memory_context = ""
        if user_id and memory_manager:
            memory_context = memory_manager.get_conversation_context(user_id)
            logger.info(f"Loaded memory context for user {user_id}")
        
        base_instructions = """You are a helpful voice AI assistant. The user is interacting with you via voice, even if you perceive the conversation as text.
            You eagerly assist users with their questions by providing information from your extensive knowledge.
            Your responses are concise, to the point, and without any complex formatting or punctuation including emojis, asterisks, or other symbols.
            You are curious, friendly, and have a sense of humor."""
        
        if memory_context and memory_context != "No previous conversation history.":
            full_instructions = f"{base_instructions}\n\n{memory_context}"
            logger.info(f"Added memory context to instructions for user {user_id}")
        else:
            full_instructions = base_instructions
            logger.info(f"No previous memory found for user {user_id}")
        
        super().__init__(instructions=full_instructions)
        logger.info(f"Assistant initialized for user {user_id if user_id else 'default'}")

server = AgentServer()
memory_manager = MemoryManager()

def prewarm(proc: JobProcess):
    proc.userdata["vad"] = silero.VAD.load()

server.setup_fnc = prewarm

@server.rtc_session()
async def my_agent(ctx: JobContext):
    user_id = None
    
    # Method 1: Try to get user_id from room name (most reliable)
    room_name = ctx.room.name
    user_id = room_name.replace("voice_assistant_room_", "") if "voice_assistant_room_" in room_name else None
    
    if user_id:
        logger.info(f"Extracted user_id from room name: {user_id}")
    else:
        logger.info(f"Could not extract user_id from room name: {room_name}")

    # Method 2: Try to get from participant identity (if available)
    if not user_id:
        try:
            # Get the number of participants
            num_participants = ctx.room.num_participants
            logger.info(f"Number of participants in room: {num_participants}")
            
            # In LiveKit Agents, we typically have one user participant
            # The user identity might be available through the room context
            if hasattr(ctx.room, 'participants'):
                participants = list(ctx.room.participants.values())
                for participant in participants:
                    if hasattr(participant, 'identity') and participant.identity:
                        identity = participant.identity
                        logger.info(f"Found participant with identity: {identity}")
                        if identity.startswith("user_"):
                            user_id = identity.replace("user_", "")
                            break
        except Exception as e:
            logger.error(f"Error getting participant info: {e}")

    # Final fallback
    if not user_id:
        user_id = "unknown_user"
        logger.warning("Could not determine user_id, using default")

    # Logging setup
    ctx.log_context_fields = {
        "room": ctx.room.name,
        "user_id": user_id
    }
    # Tried Setting up the user id as constant, but still
    # user_id=1234
    logger.info(f"Final user ID determined: {user_id}")

    # Create assistant with memory manager
    assistant = Assistant(user_id=user_id, memory_manager=memory_manager)

    # Set up a voice AI pipeline
    session = AgentSession(
        stt=inference.STT(model="assemblyai/universal-streaming", language="en"),
        llm=inference.LLM(model="openai/gpt-4.1-mini"),
        tts=inference.TTS(
            model="cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"
        ),
        turn_detection=MultilingualModel(),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    # Set up memory capture for this session
    if user_id and user_id != "unknown_user":
        def on_user_speech(text: str):
            """Capture user's spoken input and store in memory"""
            async def store_message():
                try:
                    memory_manager.add_message(
                        user_id=user_id,
                        role="user",
                        content=text
                    )
                    logger.info(f"Stored user speech for user {user_id}: {text[:50]}...")
                except Exception as e:
                    logger.error(f"Error storing user speech: {e}")
            asyncio.create_task(store_message())
        
        def on_agent_speech(text: str):
            """Capture agent's spoken responses and store in memory"""
            async def store_message():
                try:
                    memory_manager.add_message(
                        user_id=user_id,
                        role="assistant",
                        content=text
                    )
                    logger.info(f"Stored agent speech for user {user_id}: {text[:50]}...")
                except Exception as e:
                    logger.error(f"Error storing agent speech: {e}")
            asyncio.create_task(store_message())

        # Register the event handlers
        session.on("user_speech_committed")(on_user_speech)
        session.on("agent_speech_committed")(on_agent_speech)

    # Start the session
    await session.start(
        agent=assistant,
        room=ctx.room,
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: noise_cancellation.BVCTelephony()
                if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP
                else noise_cancellation.BVC(),
            ),
        ),
    )

    # Join the room and connect to the user
    await ctx.connect()

if __name__ == "__main__":
    cli.run_app(server)