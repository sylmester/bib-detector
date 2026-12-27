# majority vote, check against bib list

"""Majority vote per track, limited to registered bibs."""

from collections import Counter


class BibVoter:
    def __init__(self, first_bib, last_bib):
        self.registered_bibs = set(range(first_bib, last_bib + 1))
        self.votes = {}  # track_id -> Counter of bib numbers

    def add(self, track_id, bib_number):
        if bib_number not in self.registered_bibs:
            return
        if track_id not in self.votes:
            self.votes[track_id] = Counter()
        self.votes[track_id][bib_number] += 1

    def winner(self, track_id):
        if track_id not in self.votes:
            return None
        most_common = self.votes[track_id].most_common(1)
        bib_number = most_common[0][0]
        return bib_number