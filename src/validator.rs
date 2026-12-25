use regex::Regex;
use unicode_segmentation::UnicodeSegmentation;

pub fn validate_content(text: &str, char_limit: usize) -> (bool, Option<String>) {
    if text.trim().is_empty() {
        return (false, Some("Generated content is empty".to_string()));
    }

    // Bluesky limits posts by graphemes, not bytes.
    let length = text.graphemes(true).count();
    if length > char_limit {
        return (false, Some(format!("Content exceeds character limit ({}/{})", length, char_limit)));
    }

    let words: Vec<&str> = text.split_whitespace().collect();
    if words.len() > 5 {
        for i in 0..words.len() - 2 {
            let phrase = format!("{} {} {}", words[i], words[i+1], words[i+2]).to_lowercase();
            let count = text.to_lowercase().matches(&phrase).count();
            if count > 2 {
                return (false, Some("Content contains repetitive patterns".to_string()));
            }
        }
    }

    let placeholders = [
        "lorem ipsum", "[placeholder]", "todo", "xxx", "test test",
        "sample text", "example post", "generated text"
    ];
    let text_lower = text.to_lowercase();
    for placeholder in placeholders {
        // Whole words only: "todo" must not match "mastodon".
        let whole = Regex::new(&format!(r"(?:^|\W){}(?:\W|$)", regex::escape(placeholder))).unwrap();
        if whole.is_match(&text_lower) {
            return (false, Some(format!("Content contains placeholder text: {}", placeholder)));
        }
    }

    if text.chars().filter(|&c| c == '!').count() > 3 || text.chars().filter(|&c| c == '?').count() > 3 {
        return (false, Some("Content contains excessive punctuation".to_string()));
    }

    if text.matches("...").count() > 2 {
        return (false, Some("Content contains excessive ellipses".to_string()));
    }

    if length > 20 && text.chars().all(|c| !c.is_alphabetic() || c.is_uppercase()) {
        return (false, Some("Content is all caps".to_string()));
    }

    let url_regex = Regex::new(r"http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+").unwrap();
    if url_regex.find_iter(text).count() > 2 {
        return (false, Some("Content contains too many URLs".to_string()));
    }

    if text.trim().graphemes(true).count() < 10 {
        return (false, Some("Content is too short (minimum 10 characters)".to_string()));
    }

    (true, None)
}

#[cfg(test)]
mod tests {
    use super::validate_content;

    #[test]
    fn placeholder_words_inside_other_words_are_allowed() {
        for text in ["I moved over to Mastodon today", "The latest testing went well"] {
            assert_eq!(validate_content(text, 300), (true, None), "{text}");
        }
    }

    #[test]
    fn whole_placeholders_are_still_rejected() {
        for text in [
            "TODO: write this properly",
            "Some [placeholder] text here",
            "Call me on xxx today",
            "Lorem ipsum dolor sit amet",
        ] {
            assert!(!validate_content(text, 300).0, "{text}");
        }
    }

    #[test]
    fn the_limit_counts_graphemes_not_bytes() {
        for unit in ["é", "e\u{301}", "🎉", "👨‍👩‍👧"] {
            let at_limit = format!("Hello there {}", unit.repeat(8));
            assert_eq!(validate_content(&at_limit, 20), (true, None), "{unit}");
            let over = format!("Hello there {}", unit.repeat(9));
            assert!(!validate_content(&over, 20).0, "{unit}");
        }
    }

    #[test]
    fn the_minimum_length_counts_graphemes_not_bytes() {
        assert!(!validate_content("ééééé", 300).0);
    }

    #[test]
    fn a_third_ellipsis_is_rejected_as_in_the_python_bot() {
        assert!(validate_content("Well... maybe... we shall see", 300).0);
        assert!(!validate_content("Well... maybe... we shall... see", 300).0);
    }
}
