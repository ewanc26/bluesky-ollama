#!/usr/bin/env python3
"""Tests for generation failures, placeholders and length limits."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import ollama_gen
from main import validate_content


class GenerationFailure(unittest.TestCase):
    def test_a_failed_generation_raises_instead_of_returning_post_text(self):
        with mock.patch.object(ollama_gen.ollama, 'Client') as client:
            client.return_value.generate.side_effect = ConnectionError('refused')
            with self.assertRaises(ConnectionError):
                ollama_gen.generate_post(['an earlier post'], 'some-model', 280)


class Placeholders(unittest.TestCase):
    def test_placeholder_words_inside_other_words_are_allowed(self):
        for text in ('I moved over to Mastodon today', 'The latest testing went well'):
            self.assertEqual(validate_content(text), (True, None), text)

    def test_whole_placeholders_are_still_rejected(self):
        for text in ('TODO: write this properly', 'Some [placeholder] text here',
                     'Call me on xxx today', 'Lorem ipsum dolor sit amet'):
            self.assertFalse(validate_content(text)[0], text)


class GraphemeLimits(unittest.TestCase):
    family = '\U0001F468\u200D\U0001F469\u200D\U0001F467'

    def generate(self, text, limit):
        with mock.patch.object(ollama_gen.ollama, 'Client') as client:
            client.return_value.generate.return_value = {'response': text}
            return ollama_gen.generate_post(['an earlier post'], 'some-model', limit)

    def test_a_long_post_is_cut_between_graphemes(self):
        for unit in ('e\u0301', self.family):
            self.assertEqual(self.generate(unit * 20, 10), unit * 10, unit)

    def test_the_limit_counts_graphemes(self):
        text = 'Hello there ' + self.family * 8
        self.assertEqual(validate_content(text, 20), (True, None))
        self.assertEqual(self.generate(text, 20), text)
        self.assertFalse(validate_content(text + self.family, 20)[0])


if __name__ == '__main__':
    unittest.main()
