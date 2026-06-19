import os
from redislite.falkordb_client import FalkorDB

db_path = 'blackboard.db'
if os.path.exists(db_path):
    os.remove(db_path)

db = FalkorDB(db_path)
print("Connected to FalkorDBLite at", db_path)

# Select graph
graph = db.select_graph('test_graph')

create_res = graph.query("CREATE (:Person {name: 'Alice'})-[:KNOWS]->(:Person {name: 'Bob'})")
print("Create response:", create_res)

query_res = graph.query("MATCH (p:Person)-[:KNOWS]->(friend) RETURN p.name, friend.name")
print("Query result:")
for record in query_res.result_set:
    print(record)

print("Done testing!")
