"""FastAPI application for fraud agent with Google ADK and WebSocket audio streaming."""

import os
import json
import asyncio
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from google import genai
from google.genai import types
from google.genai.types import Modality

# Import ADK components
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.events import Event

# Import the root agent from our agents module
from fraud_agent.agents.root_agent import root_agent


# Load environment variables
load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler."""
    # Startup
    print("Starting Fraud Agent Server with Google ADK...")
    yield
    # Shutdown
    print("Shutting down Fraud Agent Server...")


app = FastAPI(
    title="Fraud Agent Demo",
    description="Google ADK Fraud Detection Voice Agent with Gemini Live API",
    version="0.1.0",
    lifespan=lifespan,
)

# Get the frontend directory path
FRONTEND_DIR = Path(__file__).parent / "frontend"


@app.get("/")
async def serve_frontend():
    """Serve the main frontend HTML page."""
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "fraud-agent-adk"}


# Create session service for ADK
session_service = InMemorySessionService()


@app.websocket("/ws/audio")
async def websocket_audio_endpoint(websocket: WebSocket):
    """WebSocket endpoint for bidirectional audio streaming with Google ADK."""
    await websocket.accept()
    print("WebSocket connection accepted")

    # Get Vertex AI configuration
    project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
    location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")

    if not project_id:
        await websocket.send_json({
            "type": "error",
            "message": "GOOGLE_CLOUD_PROJECT not configured"
        })
        await websocket.close()
        return

    # Generate unique user and session IDs for this connection
    user_id = f"user_{uuid.uuid4().hex[:8]}"
    session_id = f"session_{uuid.uuid4().hex[:8]}"

    # Create a runner for the ADK agent
    runner = Runner(
        agent=root_agent,
        app_name="fraud_support_agent",
        session_service=session_service,
    )

    # Create Gemini client using Vertex AI for the Live API connection
    # ADK handles the agent logic, but we still need raw Live API for audio streaming
    client = genai.Client(
        vertexai=True,
        project=project_id,
        location=location
    )

    # Build tool declarations from the root agent's tools
    tool_declarations = []
    tool_functions = {}

    # Extract tools from the root agent
    if hasattr(root_agent, 'tools') and root_agent.tools:
        for tool in root_agent.tools:
            if hasattr(tool, 'func'):
                func = tool.func
                func_name = func.__name__
                tool_functions[func_name] = func

                # Build parameter schema from function signature
                import inspect
                sig = inspect.signature(func)
                properties = {}
                required = []

                for param_name, param in sig.parameters.items():
                    if param_name in ('self', 'cls'):
                        continue
                    param_type = "string"  # Default type
                    if param.annotation != inspect.Parameter.empty:
                        if param.annotation == bool:
                            param_type = "boolean"
                        elif param.annotation in (int, float):
                            param_type = "number"

                    properties[param_name] = {
                        "type": param_type,
                        "description": f"Parameter {param_name}"
                    }

                    if param.default == inspect.Parameter.empty:
                        required.append(param_name)

                tool_declarations.append(
                    types.FunctionDeclaration(
                        name=func_name,
                        description=func.__doc__ or f"Function {func_name}",
                        parameters={
                            "type": "object",
                            "properties": properties,
                            "required": required
                        }
                    )
                )

    # Also add tools from sub-agents
    if hasattr(root_agent, 'sub_agents') and root_agent.sub_agents:
        for sub_agent in root_agent.sub_agents:
            if hasattr(sub_agent, 'tools') and sub_agent.tools:
                for tool in sub_agent.tools:
                    if hasattr(tool, 'func'):
                        func = tool.func
                        func_name = func.__name__
                        if func_name not in tool_functions:  # Avoid duplicates
                            tool_functions[func_name] = func

                            import inspect
                            sig = inspect.signature(func)
                            properties = {}
                            required = []

                            for param_name, param in sig.parameters.items():
                                if param_name in ('self', 'cls'):
                                    continue
                                param_type = "string"
                                if param.annotation != inspect.Parameter.empty:
                                    if param.annotation == bool:
                                        param_type = "boolean"
                                    elif param.annotation in (int, float):
                                        param_type = "number"

                                properties[param_name] = {
                                    "type": param_type,
                                    "description": f"Parameter {param_name}"
                                }

                                if param.default == inspect.Parameter.empty:
                                    required.append(param_name)

                            tool_declarations.append(
                                types.FunctionDeclaration(
                                    name=func_name,
                                    description=func.__doc__ or f"Function {func_name}",
                                    parameters={
                                        "type": "object",
                                        "properties": properties,
                                        "required": required
                                    }
                                )
                            )

    # Get the system instruction from the root agent
    system_instruction = root_agent.instruction if hasattr(root_agent, 'instruction') else ""

    # Configure for Live API with UK English voice
    # Note: Native audio model has limited accent control. Using system instruction to reinforce British English.
    config = types.LiveConnectConfig(
        response_modalities=[Modality.AUDIO],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                    voice_name="Charon"
                )
            ),
            language_code="en-GB",
        ),
        system_instruction=types.Content(
            parts=[types.Part(text=f"""CRITICAL VOICE INSTRUCTION: You MUST speak with a British English (UK) accent at all times. 
Use British pronunciation (e.g., "schedule" as "shed-yool", "either" as "eye-ther", non-rhotic R sounds).
Use British vocabulary (e.g., "mobile" not "cell phone", "post" not "mail", "flat" not "apartment").
You are a British bank employee speaking to British customers.

{system_instruction}""")]
        ),
        tools=[types.Tool(function_declarations=tool_declarations)] if tool_declarations else None,
    )

    try:
        # Connect to Gemini Live API via Vertex AI
        async with client.aio.live.connect(
            model="gemini-live-2.5-flash-native-audio",
            config=config
        ) as session:
            print("Connected to Gemini Live API via Vertex AI using ADK agent configuration")

            # Notify client that connection is ready
            await websocket.send_json({
                "type": "connected",
                "message": "Connected to Gemini Live API with Google ADK",
                "agent": root_agent.name if hasattr(root_agent, 'name') else "fraud_support_agent",
                "tools_loaded": len(tool_functions)
            })

            # Send initial prompt to trigger the agent's greeting
            await session.send(
                input="The customer has just connected to the call. Greet them warmly, introduce yourself, and ask for their name to begin verification. Then WAIT for them to respond - do not call any tools yet.",
                end_of_turn=True
            )

            # Create tasks for bidirectional streaming
            async def receive_from_client():
                """Receive audio from client and send to Gemini."""
                try:
                    while True:
                        data = await websocket.receive()

                        if "bytes" in data:
                            # Binary audio data
                            audio_bytes = data["bytes"]
                            await session.send(
                                input=types.LiveClientRealtimeInput(
                                    media_chunks=[
                                        types.Blob(
                                            data=audio_bytes,
                                            mime_type="audio/pcm;rate=16000"
                                        )
                                    ]
                                )
                            )
                        elif "text" in data:
                            # JSON message from client
                            message = json.loads(data["text"])
                            if message.get("type") == "text":
                                # Send text message to Gemini
                                await session.send(
                                    input=message.get("content", ""),
                                    end_of_turn=True
                                )
                            elif message.get("type") == "end":
                                # Client wants to end the conversation
                                print("Client requested end of conversation")
                                break
                        elif data.get("type") == "websocket.disconnect":
                            print("WebSocket disconnect received")
                            break

                except WebSocketDisconnect:
                    print("Client WebSocket disconnected")
                except asyncio.CancelledError:
                    print("Receive from client task cancelled")
                except Exception as e:
                    print(f"Error receiving from client: {e}")
                    import traceback
                    traceback.print_exc()
                finally:
                    print("receive_from_client task ending")

            async def send_to_client():
                """Receive responses from Gemini and send to client."""
                try:
                    while True:
                        async for response in session.receive():
                            # Handle different response types
                            if response.server_content:
                                # Check for interruption FIRST - this happens when user speaks while agent is talking
                                if response.server_content.interrupted:
                                    print("[Gemini] Agent was interrupted by user")
                                    await websocket.send_json({
                                        "type": "interrupted"
                                    })
                                    # Don't process further content from this interrupted turn
                                    continue

                                if response.server_content.model_turn:
                                    for part in response.server_content.model_turn.parts:
                                        if part.inline_data:
                                            # Audio data - send as binary
                                            await websocket.send_bytes(part.inline_data.data)
                                        elif part.text:
                                            # Text response
                                            await websocket.send_json({
                                                "type": "text",
                                                "content": part.text
                                            })

                                # Check if turn is complete
                                if response.server_content.turn_complete:
                                    await websocket.send_json({
                                        "type": "turn_complete"
                                    })

                                # Check for grounding metadata
                                if hasattr(response.server_content, 'grounding_metadata') and response.server_content.grounding_metadata:
                                    await websocket.send_json({
                                        "type": "grounding",
                                        "metadata": str(response.server_content.grounding_metadata)
                                    })

                            # Handle tool calls - execute the function and send result back
                            if response.tool_call:
                                tool_call = response.tool_call
                                function_calls = tool_call.function_calls if hasattr(tool_call, 'function_calls') else []

                                for fc in function_calls:
                                    func_name = fc.name
                                    func_args = dict(fc.args) if fc.args else {}
                                    func_id = fc.id if hasattr(fc, 'id') else None

                                    # Send tool call to UI with ADK agent context
                                    await websocket.send_json({
                                        "type": "tool_call",
                                        "name": func_name,
                                        "args": func_args,
                                        "id": func_id,
                                        "source": "adk_agent"
                                    })
                                    print(f"[ADK] Tool call: {func_name}({func_args})")

                                    # Execute the function
                                    if func_name in tool_functions:
                                        try:
                                            result = tool_functions[func_name](**func_args)
                                            print(f"[ADK] Tool result: {result}")

                                            # Send result to UI
                                            await websocket.send_json({
                                                "type": "tool_result",
                                                "name": func_name,
                                                "result": result,
                                                "source": "adk_agent"
                                            })

                                            # Send result back to Gemini
                                            await session.send(
                                                input=types.LiveClientToolResponse(
                                                    function_responses=[
                                                        types.FunctionResponse(
                                                            name=func_name,
                                                            id=func_id,
                                                            response=result
                                                        )
                                                    ]
                                                )
                                            )
                                        except Exception as e:
                                            error_result = {"error": str(e)}
                                            print(f"[ADK] Tool error: {e}")

                                            await websocket.send_json({
                                                "type": "tool_error",
                                                "name": func_name,
                                                "error": str(e),
                                                "source": "adk_agent"
                                            })

                                            # Send error back to Gemini
                                            await session.send(
                                                input=types.LiveClientToolResponse(
                                                    function_responses=[
                                                        types.FunctionResponse(
                                                            name=func_name,
                                                            id=func_id,
                                                            response=error_result
                                                        )
                                                    ]
                                                )
                                            )
                                    else:
                                        print(f"[ADK] Unknown function: {func_name}")
                                        await websocket.send_json({
                                            "type": "tool_error",
                                            "name": func_name,
                                            "error": f"Unknown function: {func_name}",
                                            "source": "adk_agent"
                                        })

                            # Handle tool call cancellation
                            if hasattr(response, 'tool_call_cancellation') and response.tool_call_cancellation:
                                await websocket.send_json({
                                    "type": "tool_cancelled",
                                    "ids": list(response.tool_call_cancellation.ids) if hasattr(response.tool_call_cancellation, 'ids') else []
                                })
                                print(f"[ADK] Tool call cancelled: {response.tool_call_cancellation}")

                            # Handle setup complete
                            if hasattr(response, 'setup_complete') and response.setup_complete:
                                await websocket.send_json({
                                    "type": "setup_complete",
                                    "message": "ADK agent session ready"
                                })
                                print("[ADK] Setup complete")

                            # Check for go_away signal (session ending)
                            if hasattr(response, 'go_away') and response.go_away:
                                print("[ADK] Received go_away signal from Gemini")
                                return

                        # The receive() iterator completed, wait a bit before checking again
                        await asyncio.sleep(0.1)

                except asyncio.CancelledError:
                    print("Send to client task cancelled")
                except Exception as e:
                    print(f"Error sending to client: {e}")
                    import traceback
                    traceback.print_exc()

            async def keepalive():
                """Send periodic keepalive to prevent Gemini Live API timeout."""
                try:
                    # Send empty/silent audio every 5 seconds to keep connection alive
                    # 16000 Hz * 0.1 sec * 2 bytes = 3200 bytes of silence
                    silence = bytes(3200)
                    while True:
                        await asyncio.sleep(5)
                        await session.send(
                            input=types.LiveClientRealtimeInput(
                                media_chunks=[
                                    types.Blob(
                                        data=silence,
                                        mime_type="audio/pcm;rate=16000"
                                    )
                                ]
                            )
                        )
                except asyncio.CancelledError:
                    pass
                except Exception as e:
                    print(f"Keepalive error: {e}")

            # Run all tasks concurrently
            receive_task = asyncio.create_task(receive_from_client())
            send_task = asyncio.create_task(send_to_client())
            keepalive_task = asyncio.create_task(keepalive())

            # Wait for the receive task to complete (client disconnect)
            try:
                await receive_task
            finally:
                # Cancel the other tasks
                send_task.cancel()
                keepalive_task.cancel()

                # Wait for them to finish cancelling
                await asyncio.gather(send_task, keepalive_task, return_exceptions=True)

    except Exception as e:
        print(f"WebSocket error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
        except:
            pass
    finally:
        print("WebSocket connection closed")
        # Clean up the session
        try:
            await runner.close()
        except:
            pass


# Mount static files for frontend assets
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

