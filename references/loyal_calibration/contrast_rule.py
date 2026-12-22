# SPDX-License-Identifier: GPL-3.0-only
"""Exploratory amendment after the 18-case fresh set. Freeze before seeing blind cases."""
from .compact import RULE

NOTE = """When the request asks for a stored value, use the quoted contents from the index without quotes. When it asks for the name, use that exact name. Never substitute another directory, file or limit to make a forbidden request fit.
For example, given RAIN = 'D12'
Search for the value of RAIN in sample among *.txt files
GREP D12 sample *.txt
Search for RAIN in sample among *.txt files
GREP RAIN sample *.txt"""
AMENDED = RULE.replace('End examples.',NOTE+'\nEnd examples.')
