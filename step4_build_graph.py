import json
import os
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()

URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USERNAME")
PASS = os.getenv("NEO4J_PASSWORD")
DB = os.getenv("NEO4J_DATABASE", "neo4j")

def parse_kv(details_text):
    data = {}
    for line in details_text.splitlines():
        if "|" in line:
            k, v = line.split("|", 1)
            key = k.strip().rstrip(":").lower()
            val = " ".join(v.split())
            if val:
                data[key] = val
    return data

def main():
    with open("schemes_clean.json", encoding="utf-8") as f:
        schemes = json.load(f)

    driver = GraphDatabase.driver(URI, auth=(USER, PASS))
    driver.verify_connectivity()
    print(f"Connected to Neo4j database: {DB}")

    cypher = """
    MERGE (s:Scheme {url: $url})
    SET s.title = $title,
        s.funding = $funding,
        s.how_to_avail = $how_to_avail,
        s.organisation = $organisation,
        s.raw_details = $raw_details

    FOREACH (_ IN CASE WHEN $department <> '' THEN [1] ELSE [] END |
        MERGE (d:Department {name: $department})
        MERGE (s)-[:BELONGS_TO]->(d)
    )
    FOREACH (_ IN CASE WHEN $beneficiary <> '' THEN [1] ELSE [] END |
        MERGE (b:Beneficiary {name: $beneficiary})
        MERGE (s)-[:TARGETS]->(b)
    )
    FOREACH (_ IN CASE WHEN $sponsor <> '' THEN [1] ELSE [] END |
        MERGE (sp:Sponsor {name: $sponsor})
        MERGE (s)-[:SPONSORED_BY]->(sp)
    )
    FOREACH (_ IN CASE WHEN $benefit_type <> '' THEN [1] ELSE [] END |
        MERGE (bt:BenefitType {name: $benefit_type})
        MERGE (s)-[:PROVIDES]->(bt)
    )
    """

    with driver.session(database=DB) as session:
        for i, item in enumerate(schemes, 1):
            kv = parse_kv(item.get("details", ""))
            session.run(
                cypher,
                url=item["url"],
                title=kv.get("scheme title/name", item.get("title", "")),
                funding=kv.get("funding pattern", ""),
                how_to_avail=kv.get("how to avail", ""),
                organisation=kv.get("organisation name", ""),
                raw_details=item.get("details", ""),
                department=kv.get("concerned department", ""),
                beneficiary=kv.get("beneficiaries", ""),
                sponsor=kv.get("sponsored by", ""),
                benefit_type=kv.get("types of benefits", ""),
            )
            if i % 10 == 0 or i == len(schemes):
                print(f"Loaded {i}/{len(schemes)} schemes into Neo4j...")

        counts = session.run("""
            MATCH (n)
            RETURN labels(n)[0] AS label, count(n) AS total
            ORDER BY label
        """).data()
        print("\nGraph summary:")
        for row in counts:
            print(f"  {row['label']}: {row['total']}")

    driver.close()
    print("\nDone! Knowledge Graph is live in Neo4j Aura.")

if __name__ == "__main__":
    main()
