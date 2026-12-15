from langgraph.graph import StateGraph, END

from agents.document_agent import document_agent
from agents.matching_agent import matching_agent
from agents.discrepancy_agent import discrepancy_agent
from agents.resolution_agent import resolution_agent


def after_document(state):
    """If nothing could be read from the invoice, skip straight to the decision."""
    return "match" if state["document"]["line_items"] else "resolution"


def after_match(state):
    """If no purchase order was found, there is nothing to compare, so skip to the decision."""
    return "discrepancy" if state["matching"]["matched_po"] else "resolution"


graph = StateGraph(dict)

graph.add_node("document", document_agent)
graph.add_node("match", matching_agent)
graph.add_node("discrepancy", discrepancy_agent)
graph.add_node("resolution", resolution_agent)

graph.set_entry_point("document")
graph.add_conditional_edges("document", after_document, {"match": "match", "resolution": "resolution"})
graph.add_conditional_edges("match", after_match, {"discrepancy": "discrepancy", "resolution": "resolution"})
graph.add_edge("discrepancy", "resolution")
graph.add_edge("resolution", END)

app = graph.compile()
