"""Chains the recognizers (Shazam first, AudD as backup) and the similar-song provider."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from .audd import AuddRecognizer
from .base import RecognitionError, Recognizer, SimilarProvider
from .deezer import DeezerSimilar
from .models import Track
from .shazam import ShazamRecognizer

log = logging.getLogger(__name__)


@dataclass
class Fallback:
    recognizer: Recognizer
    # True: also try it when everything before it found nothing (on the last attempt of a listen).
    # False: only try it when everything before it failed with an error.
    on_no_match: bool


class RecognitionService:
    def __init__(self, primary: Recognizer, fallbacks: list[Fallback], similar_provider: SimilarProvider) -> None:
        self.primary = primary
        self.fallbacks = fallbacks
        self.similar_provider = similar_provider

    async def identify(self, wav: bytes, final: bool) -> Track | None:
        """Identify a clip. `final` marks the last attempt of a listen, where paid fallbacks may run."""
        errors: list[str] = []
        attempted = 0
        chain = [Fallback(self.primary, on_no_match=True), *self.fallbacks]
        for index, step in enumerate(chain):
            recognizer = step.recognizer
            # Fallbacks run when everything before them errored, or (if allowed) on the final no-match.
            if index > 0 and not (errors or (step.on_no_match and final)):
                continue
            attempted += 1
            try:
                track = await recognizer.recognize(wav)
            except RecognitionError as exc:
                log.warning("%s failed: %s", recognizer.name, exc)
                errors.append(str(exc))
                continue
            if track is not None:
                return track
        if errors and len(errors) == attempted:
            raise RecognitionError("; ".join(errors))
        return None

    async def similar(self, track: Track, limit: int = 10) -> list[Track]:
        try:
            return await self.similar_provider.similar(track, limit)
        except RecognitionError as exc:
            log.warning("similar songs unavailable: %s", exc)
            return []


def build_service(audd_token: str = "") -> RecognitionService:
    token = audd_token.strip()
    return RecognitionService(
        primary=ShazamRecognizer(),
        fallbacks=[Fallback(AuddRecognizer(token), on_no_match=bool(token))],
        similar_provider=DeezerSimilar(),
    )
