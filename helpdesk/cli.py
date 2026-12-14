"""Terminal chat with the agent.  Run:  python -m helpdesk.cli"""
import asyncio
import uuid

from helpdesk.agent.graph import ask, build_graph


async def main():
    graph = await build_graph()
    thread = f"cli-{uuid.uuid4().hex[:8]}"
    print("Northwind HR & IT Helpdesk. Type 'exit' to quit.\n")
    while True:
        try:
            q = input("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if q.lower() in {"exit", "quit"}:
            break
        if not q:
            continue
        r = await ask(graph, q, thread)
        print(f"bot> {r['answer']}")
        if r["sources"]:
            print("     sources:", "; ".join(r["sources"]))
        if r["guard"].get("blocked"):
            print("     [guardrail]", r["guard"]["reason"])
        print()


if __name__ == "__main__":
    asyncio.run(main())
