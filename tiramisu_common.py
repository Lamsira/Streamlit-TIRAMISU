# -*- coding: utf-8 -*-
"""
Created on Mon Dec 7 2026

@author: fages1
"""

import matplotlib.pyplot as plt

RESET_LABEL = "↺ reset to default"
COLOR_PALETTE = list(plt.cm.tab20.colors) + list(plt.cm.Set3.colors)
STATUS_OPTIONS = ["Maximum", "Very high", "High", "Low", "Very low", "Remove species", "User preset"]
DONE_STATUSES = ("Maximum", "Very high", "High", "Remove species", "User preset")
