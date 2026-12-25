#!/usr/bin/env python3
"""Tests for generation failures and placeholder matching."""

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


if __name__ == '__main__':
    unittest.main()
