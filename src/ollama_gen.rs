use ollama_rs::Ollama;
use ollama_rs::generation::completion::request::GenerationRequest;
use tracing::{info, debug};
use anyhow::Result;
use unicode_segmentation::UnicodeSegmentation;

pub async fn generate_post(posts: Vec<String>, model_name: String, char_limit: usize) -> Result<String> {
    let ollama = Ollama::default();

    if posts.is_empty() {
        // Returning a message as text would let it be validated and posted.
        anyhow::bail!("No posts provided for generation");
    }

    let sample_size = std::cmp::min(20, posts.len());
    let sample_posts = &posts[..sample_size];
    let posts_context = sample_posts.iter().map(|p| format!("- {}", p)).collect::<Vec<_>>().join("\n\n");

    let prompt = format!(
        "You are a creative social media post generator. Based on the following posts from a Bluesky account, generate a single new post that matches the style, tone, and topics of the original content.\n\nExample posts from the account:\n{}\n\nGuidelines:\n- Match the writing style, tone, and personality of the original posts\n- Keep it concise and engaging\n- Do not exceed {} characters\n- Do not include hashtags unless they were common in the examples\n- Make it feel natural and authentic to the account's voice\n- Focus on similar topics or themes\n- DO NOT use quotation marks or indicate this is a generated post\n\nGenerate only the post text, nothing else:",
        posts_context, char_limit
    );

    debug!("Generating post with model: {}", model_name);

    let res = ollama.generate(GenerationRequest::new(model_name, prompt)).await?;
    let mut generated_text = res.response.trim().to_string();

    generated_text = generated_text.trim_matches(|c| c == '"' || c == '\'').to_string();

    truncate_to_limit(&mut generated_text, char_limit);

    info!("Generated post ({} chars): {}", generated_text.len(), generated_text);
    Ok(generated_text)
}

/// Shortens an over-long post, preferring a sentence or word boundary.
fn truncate_to_limit(text: &mut String, char_limit: usize) {
    // Graphemes are what Bluesky counts, and cutting at one cannot split a character.
    let Some((cut, _)) = text.grapheme_indices(true).nth(char_limit) else {
        return;
    };
    text.truncate(cut);

    let far_enough = |end: &usize, share: f32| {
        text[..*end].graphemes(true).count() as f32 > char_limit as f32 * share
    };
    if let Some(period) = text.rfind('.').filter(|i| far_enough(i, 0.7)) {
        text.truncate(period + 1);
    } else if let Some(space) = text.rfind(' ').filter(|i| far_enough(i, 0.8)) {
        text.truncate(space);
    }
}

#[cfg(test)]
mod tests {
    use super::{generate_post, truncate_to_limit};

    #[tokio::test]
    async fn no_source_posts_is_an_error_not_post_text() {
        assert!(generate_post(Vec::new(), "some-model".to_string(), 300).await.is_err());
    }

    #[test]
    fn truncation_counts_graphemes_and_never_splits_one() {
        let mut early_period = "ab. cdefg hij".to_string();
        truncate_to_limit(&mut early_period, 10);
        assert_eq!(early_period, "ab. cdefg");

        let family = "👨‍👩‍👧";
        let mut fits = family.repeat(10);
        truncate_to_limit(&mut fits, 10);
        assert_eq!(fits, family.repeat(10));

        for unit in ["é", "e\u{301}", "🎉", family] {
            let mut long = format!("a{}", unit.repeat(20));
            truncate_to_limit(&mut long, 10);
            assert_eq!(long, format!("a{}", unit.repeat(9)), "{unit}");
        }
    }
}
