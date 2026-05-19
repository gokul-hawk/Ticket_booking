import os
import operator
from typing import Annotated, TypedDict, Sequence
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage
from langgraph.graph import StateGraph, START, END
from langchain_core.tools import tool
from langgraph.prebuilt import ToolNode
import db

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]

@tool
def check_movies() -> str:
    movies = db.get_movies()
    return f"Available movies: {', '.join(movies)}"

@tool
def check_times(movie: str) -> str:
    times = db.get_times(movie)
    if not times:
        return f"No showtimes found for {movie}."
    return f"Showtimes for {movie}: {', '.join(times)}"

@tool
def check_available_seats(movie: str, time: str) -> str:
    seats = db.get_available_seats(movie, time)
    if not seats:
        return f"No available seats for {movie} at {time}."
    return f"Available seats: {', '.join(seats)}"

@tool
def book_theater_seat(movie: str, time: str, seat_number: str, user_name: str) -> str:
    success = db.book_seat(movie, time, seat_number, user_name)
    if success:
        return f"Successfully booked seat {seat_number} for {movie} at {time} for {user_name}."
    return f"Failed to book seat {seat_number}. It might be already booked or invalid."

tools = [check_movies, check_times, check_available_seats, book_theater_seat]

llm = ChatGroq(model="llama3-8b-8192", temperature=0)
llm_with_tools = llm.bind_tools(tools)

def chatbot(state: AgentState):
    return {"messages": [llm_with_tools.invoke(state["messages"])]}

graph_builder = StateGraph(AgentState)
graph_builder.add_node("chatbot", chatbot)

tool_node = ToolNode(tools=tools)
graph_builder.add_node("tools", tool_node)

graph_builder.add_conditional_edges(
    "chatbot",
    lambda state: "tools" if state["messages"][-1].tool_calls else END,
)
graph_builder.add_edge("tools", "chatbot")
graph_builder.add_edge(START, "chatbot")

agent_executor = graph_builder.compile()

def process_message(user_input: str, state_messages: list = None) -> tuple[str, list]:
    if state_messages is None:
        state_messages = []
    
    state_messages.append(HumanMessage(content=user_input))
    
    events = agent_executor.stream(
        {"messages": state_messages},
        stream_mode="values"
    )
    
    final_messages = None
    for event in events:
        final_messages = event["messages"]
    
    response = final_messages[-1].content
    return response, final_messages
