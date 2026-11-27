from Core.memory import AgentMemory
from Models.paper import Paper
from Agents.analyst import AnalystAgent

gnn = [
    "Graph neural networks learn node representations by message passing.",
    "We propsose a graph convolution method for molecule property prediction.",
    "Attention on graphs improves node classification accuracy.",
    "Graph neural networks for drug discovery and molecular graphs.",
]
cooking = [
    "A recipe for baking sourdough bread with a wild yeast starter.",
    "How to cook pasta with tomato sauce and fresh basil.",
    "Tips for roasting vegetables with olive oil and herbs.",
    "A guide to making soup from seasonal vegetables.",
]

papers = [Paper(paper_id=str(i), title=f"Paper {i}", abstract=text)
          for i, text in enumerate(gnn + cooking)]

memory = AgentMemory()
memory.set("papers", papers)
memory.set("topic", "graph neural networks")

AnalystAgent(memory).run()

print("\nCLUSTERS:", memory.get("clusters"))
print("\nTOP 3 RANKING:")
for r in memory.get("ranking")[:3]:
    print(r)
print("\nMAP POINTS (first 2):", memory.get("map_points")[:2])