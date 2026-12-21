"""Helpers for deriving announcements from score changes."""
from .celebrations import Celebrations


def delivery_events(registry,innings,striker,before,after,result):
    key=innings
    if key not in registry: registry[key]=Celebrations()
    tracker=registry[key]
    # Milestones belong to each individual batter.
    batter_key=(innings,striker)
    if batter_key not in registry: registry[batter_key]=Celebrations()
    batter=registry[batter_key]
    events=batter.delivery(before,after,"")
    boundary=tracker.delivery(0,0,result)
    return boundary+events
