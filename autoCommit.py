import os
import sys
import subprocess
import argparse
import textwrap
import google.generativeai as genai

# --- Prompt are designed fot AI ---
def create_prompt(diff_text):
    """Create detailed prompt for AI."""
    return textwrap.dedent( f"""
        You are an expert at writing high-quality Git commit messages.
        Your task is to produce a concise Conventional Commit (e.g., feat:, fix:, chore:, docs:, style:, refactor:, test:).

        Based on the following git diff, write an appropriate commit message.
        Return only the commit message, no explanations or markdown.

        --- GIT DIFF START ---
        {diff_text}
        --- GIT DIFF END ---

        Commit message:
        """
 )


def trim_diff(diff_text, max_chars):
    """Trim the diff to avoid exceeding the model’s token limit."""
    if not diff_text:
        return diff_text
    if max_chars and len(diff_text) > max_chars:
        head = diff_text[:max_chars]
        suffix = "\n[...diff truncated for length...]\n"
        return head + suffix
    return diff_text


def detect_provider(explicit_provider):
    """Determine the provider based on a parameter or an environment variable."""
    if explicit_provider and explicit_provider != "auto":
        return explicit_provider
    if os.environ.get("GOOGLE_API_KEY"):
        return "gemini"
    if os.environ.get("OPENAI_API_KEY"):
        return "openai"
    return "gemini"  # default: raise error if no input provided


def generate_with_gemini(diff_text, model_name):
    api_key = os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GOOGLE_API_KEY for Gemini provider.")
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel(model_name or "gemini-2.0-flash")
    response = model.generate_content(create_prompt(diff_text))
    return (response.text or "").strip().replace("`", "")


def generate_with_openai(diff_text, model_name):
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("Missing OPENAI_API_KEY for Openai provider ")
    try:
        from openai import OpenAI  # type: ignore
    except Exception as import_error:
        raise RuntimeError(
            "OpenAI is not installed. Run: pip install openai."
        ) from import_error
    client = OpenAI(api_key=api_key)
    model = model_name or "gpt-4o-mini"
    messages = [
        {"role": "system", "content": "You write concise Conventional Commit messages. Return only the message."},
        {"role": "user", "content": create_prompt(diff_text)},
    ]
    completion = client.chat.completions.create(model=model, messages=messages)
    content = completion.choices[0].message.content or ""
    return content.strip().replace("`", "")


def generate_commit_message(diff_text, provider, model_name):
    """Call the provider’s API to generate a commit message."""
    if not diff_text:
        return "chore: initial commit or no changes staged"
    if provider == "openai":
        return generate_with_openai(diff_text, model_name)
    if provider == "gemini":
        return generate_with_gemini(diff_text, model_name)
    # Fallback
    return generate_with_gemini(diff_text, model_name)


def get_staged_diff():
    """Retrieve the contents of the changes that have been staged (git add .)"""
    try:
        result = subprocess.run(
            ['git', 'diff', '--staged'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace',
            check=True
        )
        if not result.stdout:
            print("No changes have been staged. Please run 'git add .' first.")
            sys.exit(0)
        return result.stdout
    except subprocess.CalledProcessError:
        print("Error running 'git diff'. Are you inside a Git repository?")
        sys.exit(1)
    except FileNotFoundError:
        print("Error: The 'git' command does not exist. Is Git installed?")
        sys.exit(1)


def write_to_commit_msg_file(commit_msg_file_path, commit_message):
    """Write the message into the commit message file (prepare-commit-msg hook)"""
    try:
        with open(commit_msg_file_path, 'r', encoding='utf-8', errors='ignore') as f:
            existing = f.read()
    except FileNotFoundError:
        existing = ""

    non_comment_lines = [
        line for line in existing.splitlines()
        if line.strip() and not line.lstrip().startswith('#')
    ]

    # If the user has passed -m or the file already contains content, do not overwrite.
    if non_comment_lines:
        return

    comment_lines = [
        line for line in existing.splitlines()
        if line.lstrip().startswith('#')
    ]
    new_content_parts = [commit_message.strip(), ""]
    if comment_lines:
        new_content_parts.append("\n".join(comment_lines))
    new_content = "\n".join(new_content_parts) + "\n"
    with open(commit_msg_file_path, 'w', encoding='utf-8') as f:
        f.write(new_content)
    print(commit_message)


def parse_args():
    parser = argparse.ArgumentParser(description="AI Commit Message Generator")
    parser.add_argument("--provider", choices=["auto", "gemini", "openai"], default="auto", help="Choose provider or auto by ENV")
    parser.add_argument("--model", default=None, help=" Name of model (Ex: gemini-1.5-pro, gpt-4o-mini)")
    parser.add_argument("--max-chars", type=int, default=30000, help="Limit the diff characters before sending to AI.")
    parser.add_argument("--output-file", default=None, help="The commit message file path is provided by prepare-commit-msg.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    provider = detect_provider(args.provider)

    staged_diff = get_staged_diff()
    trimmed_diff = trim_diff(staged_diff, args.max_chars)

    try:
        commit_message = generate_commit_message(trimmed_diff, provider, args.model)
    except Exception as e:
        print(f"Error creating commit message: {e}")
        sys.exit(1)

    if args.output_file:
        write_to_commit_msg_file(args.output_file, commit_message)
    else:
        print(commit_message)

