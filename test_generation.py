#!/usr/bin/env python3
"""Tests for generation failures."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

import ollama_gen


class GenerationFailure(unittest.TestCase):
    def test_a_failed_generation_raises_instead_of_returning_post_text(self):
        with mock.patch.object(ollama_gen.ollama, 'Client') as client:
            client.return_value.generate.side_effect = ConnectionError('refused')
            with self.assertRaises(ConnectionError):
                ollama_gen.generate_post(['an earlier post'], 'some-model', 280)


if __name__ == '__main__':
    unittest.main()
