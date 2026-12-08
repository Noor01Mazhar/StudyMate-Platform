
import os
from dotenv import load_dotenv
from openrouter import OpenRouter

load_dotenv()

def ask_ai(question):

    api_key = os.getenv("OPENROUTER_API_KEY")

    if not api_key:
        raise ValueError("OPENROUTER_API_KEY not found in .env file")

    try:
        with OpenRouter(api_key=api_key) as client:
            response = client.chat.send(
                model="openai/gpt-4o-mini",
                messages=[
                    {
                        "role": "user",
                        "content": question
                    }
                ],
                stream=False
            )

        return response.choices[0].message.content

    except Exception as e:
        raise RuntimeError(f"OpenRouter API Error: {e}")