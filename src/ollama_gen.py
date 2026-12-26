"""
Ollama post generation for the bluesky-ollama bot.

Fetches existing posts from a Bluesky account, then uses a local Ollama model
to generate new content in a matching style and tone.
"""

import logging
import os
import ollama
import regex
from clean import clean_content, get_post_text
from bsky_api import retrieve_posts

log_directory = 'log'
if not os.path.exists(log_directory):
    os.makedirs(log_directory)

logging.basicConfig(
    filename=os.path.join(log_directory, 'general.log'),
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def get_account_posts(client, client_did, limit=100):
    """Fetch and clean posts from a Bluesky account."""
    posts = retrieve_posts(client, client_did, limit)

    if posts:
        logging.debug("First post structure: %s", posts[0])

    cleaned_posts = []
    for post in posts:
        text = get_post_text(post)
        if text:
            cleaned_text = clean_content(text)
            if cleaned_text.strip():  # Only add non-empty posts
                cleaned_posts.append(cleaned_text)

    logging.info(f"Retrieved and cleaned {len(cleaned_posts)} posts from account.")
    return cleaned_posts

def generate_post(posts, model_name, char_limit):
    """
    Generate a new post using Ollama based on the provided posts.
    
    Args:
        posts: List of cleaned post texts to use as context
        model_name: Name of the Ollama model to use
        char_limit: Maximum character limit for the generated post
    
    Returns:
        Generated post text

    Raises:
        Exception: whatever the Ollama client raised, if generation fails
    """
    try:
        client = ollama.Client()

        # Prepare context from posts
        if not posts:
            logging.warning("No posts provided for generation")
            return "No content available to generate from."

        # Sample posts to include in context (limit to avoid token limits)
        sample_size = min(20, len(posts))
        sample_posts = posts[:sample_size]
        posts_context = "\n\n".join([f"- {post}" for post in sample_posts])

        # Create prompt for Ollama
        prompt = f"""You are a creative social media post generator. Based on the following posts from a Bluesky account, generate a single new post that matches the style, tone, and topics of the original content.

Example posts from the account:
{posts_context}

Guidelines:
- Match the writing style, tone, and personality of the original posts
- Keep it concise and engaging
- Do not exceed {char_limit} characters
- Do not include hashtags unless they were common in the examples
- Make it feel natural and authentic to the account's voice
- Focus on similar topics or themes
- DO NOT use quotation marks or indicate this is a generated post

Generate only the post text, nothing else:"""

        logging.debug(f"Generating post with model: {model_name}")
        
        # Generate using Ollama
        response = client.generate(model=model_name, prompt=prompt)
        generated_text = response['response'].strip()

        # Remove any quotation marks that might have been added
        generated_text = generated_text.strip('"').strip("'")

        # Bluesky counts graphemes; cutting between them never splits a character.
        graphemes = regex.findall(r'\X', generated_text)
        if len(graphemes) > char_limit:
            # Try to cut at a sentence or word boundary
            generated_text = ''.join(graphemes[:char_limit])
            last_period = generated_text.rfind('.')
            last_space = generated_text.rfind(' ')

            def position(index):
                return len(regex.findall(r'\X', generated_text[:index]))

            if last_period >= 0 and position(last_period) > char_limit * 0.7:
                generated_text = generated_text[:last_period + 1]
            elif last_space >= 0 and position(last_space) > char_limit * 0.8:
                generated_text = generated_text[:last_space]
            # Otherwise just hard cut

        logging.info(f"Generated post ({len(generated_text)} chars): {generated_text}")
        return generated_text

    except Exception as e:
        logging.error(f"Error generating post with Ollama: {e}")
        # Returning the error as text would let it be validated and posted.
        raise
