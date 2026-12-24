from logic.agent import get_agent, extract_text


question = "Какое напряжение у АКБ-001?"

try:
    for update in get_agent().stream(
        {
            "messages": [
                {"role": "user", "content": question}
            ]
        },
        config={"recursion_limit": 15},
        stream_mode="updates"
    ):
        for node, state in update.items():
            print(f"\n[Node] {node}")

            if not isinstance(state, dict):
                continue

            for message in state.get("messages", []):
                if message.type == "ai":
                    print("Tool calls:", message.tool_calls)

                    answer = extract_text(message)

                    if answer:
                        print("Answer:", answer)

                elif message.type == "tool":
                    print("Tool:", message.name)
                    print("Result:", str(message.content)[:500])

except Exception as exc:
    print("Error:", exc)