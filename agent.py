import os
import operator
from typing import Annotated, TypedDict, Sequence, Literal
from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from datetime import datetime
import db

class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    movie: str
    time: str
    seat: str
    user_name: str

llm = ChatGroq(api_key=os.environ.get("GROQ_API_KEY"), model="llama-3.3-70b-versatile", temperature=0)

def memory_node(state: AgentState):
    prompt = f"Current context: MOVIE:{state.get('movie')} TIME:{state.get('time')} SEAT:{state.get('seat')} USER:{state.get('user_name')}\n"
    prompt += "Extract new context from conversation. Output ONLY format: MOVIE|TIME|SEAT|USER. Keep existing context if not changed. Use NONE if unknown."
    text = "\n".join([m.content for m in state["messages"][-2:]])
    res = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=text)]).content.strip().split("|")
    while len(res) < 4:
        res.append("NONE")
    return {
        "movie": res[0].strip(),
        "time": res[1].strip(),
        "seat": res[2].strip(),
        "user_name": res[3].strip()
    }

def start_router(state: AgentState) -> Literal["fetch_movies", "search_seats", "check_time", "responder"]:
    print(7)
    prompt = "Route next step based on user intent: fetch_movies [if they ask for movies available], search_seats [if they ask for seats available], check_time [if they ask for times available], book_seat [if they ask to book seats], or responder. Output ONLY ONE word."
    msgs = list(state["messages"][-6:])
    decision = llm.invoke([SystemMessage(content=prompt)] + msgs).content.strip().lower()
    print(decision)
    for route in ["fetch_movies", "search_seats", "check_time", "book_seat"]:
        if route in decision: return route

    return "responder"

def fetch_movies_node(state: AgentState):
    print(5)
    movies = db.get_movies()
    return {"messages": [SystemMessage(content=f"Movies: {', '.join(movies)}")]}

def fetch_router(state: AgentState) -> Literal["check_time", "search_seats", "book_seat", "responder"]:
    print(6)
    prompt = "Route next step: check_time, search_seats, book_seat, or responder. Output ONLY ONE word."
    msgs = list(state["messages"][-6:])
    decision = llm.invoke([SystemMessage(content=prompt)] + msgs).content.strip().lower()
    for route in ["check_time", "search_seats", "book_seat"]:
        if route in decision: return route
    return "responder"

def check_time_node(state: AgentState):
    print(4)
    movie = state.get("movie", "NONE")
    if movie == "NONE":
        return {"messages": [SystemMessage(content="Cannot check times: Movie name is missing. Ask the user for the movie.")]}
    times = db.get_times(movie)
    return {"messages": [SystemMessage(content=f"Times for {movie}: {', '.join(times)}")]}

def time_router(state: AgentState) -> Literal["search_seats", "book_seat", "responder"]:
    print(3)
    prompt = "Route next step: search_seats, book_seat, or responder. Output ONLY ONE word."
    msgs = list(state["messages"][-6:])
    decision = llm.invoke([SystemMessage(content=prompt)] + msgs).content.strip().lower()
    for route in ["search_seats", "book_seat"]:
        if route in decision: return route
    return "responder"

def search_seats_node(state: AgentState):
    print(2)
    movie, time = state.get("movie", "NONE"), state.get("time", "NONE")
    if movie == "NONE" or time == "NONE":
        return {"messages": [SystemMessage(content="Cannot search seats: Need both movie and time. Ask the user for the missing info.")]}
    seats = db.get_available_seats(movie, time)
    return {"messages": [SystemMessage(content=f"Seats for {movie} at {time}: {', '.join(seats)}")]}

def seat_router(state: AgentState) -> Literal["book_seat", "responder"]:
    print(1)
    prompt = "Route next step: book_seat or responder. Output ONLY ONE word."
    msgs = list(state["messages"][-6:])
    decision = llm.invoke([SystemMessage(content=prompt)] + msgs).content.strip().lower()
    if "book_seat" in decision: return "book_seat"
    return "responder"

def book_seat_node(state: AgentState):
    print(0)
    movie, time, seat, user = state.get("movie", "NONE"), state.get("time", "NONE"), state.get("seat", "NONE"), state.get("user_name", "NONE")
    if movie == "NONE" or time == "NONE" or seat == "NONE":
        return {"messages": [SystemMessage(content="Cannot book: Missing movie, time, or seat. Ask the user for the missing info.")]}
    success = db.book_seat(movie, time, seat, user if user != "NONE" else "Guest")
    msg = "Booking successful." if success else "Booking failed."
    return {"messages": [SystemMessage(content=msg)]}

def responder_node(state: AgentState):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    prompt = f"You are a theater agent. The current date and time is {now}. The user is looking at MOVIE:{state.get('movie')} TIME:{state.get('time')} SEAT:{state.get('seat')}. Respond to the user using ONLY the information provided in the SystemMessages. DO NOT make up or hallucinate movies, times, seat layouts, or prices. If the SystemMessage says information is missing, ask the user for it."
    msgs = [SystemMessage(content=prompt)] + state["messages"][-5:]
    res = llm.invoke(msgs)
    return {"messages": [res]}

graph_builder = StateGraph(AgentState)

graph_builder.add_node("memory", memory_node)
graph_builder.add_node("fetch_movies", fetch_movies_node)
graph_builder.add_node("check_time", check_time_node)
graph_builder.add_node("search_seats", search_seats_node)
graph_builder.add_node("book_seat", book_seat_node)
graph_builder.add_node("responder", responder_node)

graph_builder.add_edge(START, "memory")
graph_builder.add_conditional_edges("memory", start_router)
graph_builder.add_conditional_edges("fetch_movies", fetch_router)
graph_builder.add_conditional_edges("check_time", time_router)
graph_builder.add_conditional_edges("search_seats", seat_router)
graph_builder.add_edge("book_seat", "responder")
graph_builder.add_edge("responder", END)

agent_executor = graph_builder.compile()

def process_message(user_input: str, agent_state: dict = None) -> tuple[str, dict]:
    if agent_state is None:
        agent_state = {
            "messages": [],
            "movie": "NONE",
            "time": "NONE",
            "seat": "NONE",
            "user_name": "NONE"
        }
    if len(agent_state["messages"]) > 10:
        agent_state["messages"] = agent_state["messages"][-10:]
    agent_state["messages"].append(HumanMessage(content=user_input))
    
    events = agent_executor.stream(agent_state, stream_mode="values")
    final_state = None
    for event in events:
        final_state = event
    
    response = final_state["messages"][-1].content
    return response, final_state
