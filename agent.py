import json
from openai import OpenAI
from dotenv import load_dotenv
from prompts import build_system_prompt
from tools.github_parser import fetch_github, extract_github_username, TOOL_DEFINITIONS

load_dotenv()

client = OpenAI()

def run_agent(cv_text):
    system_prompt = build_system_prompt(cv_text)
    github_username = extract_github_username(cv_text)
    messages = [{"role": "system", "content": system_prompt}]

    print("\nCV loaded. You can now ask questions about the candidate.")
    if github_username:
        print(f"GitHub profile found: {github_username}")
    else:
        print("No GitHub profile found in CV.")
    print("Type 'exit' to quit.\n")

    while True:
        user_input = input("You: ").strip()

        if user_input.lower() == "exit":
            print("Ending session.")
            break

        if not user_input:
            continue

        messages.append({"role": "user", "content": user_input})

        response = client.chat.completions.create(
            model="gpt-4o",
            max_tokens=1024,
            tools=TOOL_DEFINITIONS,
            messages=messages
        )

        choice = response.choices[0]

        if choice.finish_reason == "stop":
            answer = choice.message.content
            messages.append({"role": "assistant", "content": answer})
            print(f"\nAgent: {answer}\n")

        elif choice.finish_reason == "tool_calls":
            messages.append(choice.message)

            for tool_call in choice.message.tool_calls:
                if tool_call.function.name == "fetch_github":
                    print(f"\nFetching GitHub data for: {github_username}")
                    result = fetch_github(github_username)

                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": json.dumps(result)
                    })

            follow_up = client.chat.completions.create(
                model="gpt-4o",
                max_tokens=1024,
                messages=messages
            )

            answer = follow_up.choices[0].message.content
            messages.append({"role": "assistant", "content": answer})
            print(f"\nAgent: {answer}\n")