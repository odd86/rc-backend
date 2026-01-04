import random
import re
from typing import List, Optional, Set


class NorwegianFunnyCompanyNameGen:
    """
    Norwegian-ish construction/transport/logistics names with a *silly* mode.

    It mixes:
      - "normal" names (Berg Transport AS)
      - "silly" names (Donald Trump Transport AS, Turbo-Tor Anlegg AS, etc.)

    Tune silliness with `silly_weight` (0.0 -> only normal, 1.0 -> only silly).

    Usage:
        gen = NorwegianFunnyCompanyNameGen(seed=42, silly_weight=0.55)
        print(gen.generate())
        print(gen.generate_batch(20))
    """

    def __init__(
        self,
        seed: Optional[int] = None,
        suffix: str = "ENK",
        max_len: int = 48,
        silly_weight: float = 0.5,
    ):
        self.rng = random.Random(seed)
        self.suffix = suffix
        self.max_len = max_len
        self.silly_weight = max(0.0, min(1.0, silly_weight))

        # --- "Normal" Tier-1-ish pools ---
        self.terrain = ["Stein", "Fjell", "Berg", "Grunn", "Grus", "Jord", "Mark", "Skog", "Fjord", "Dal", "Leire"]
        self.geoish = ["Nordmark", "Vestfjell", "Sørstrand", "Østkanten", "Fjordbyen", "Dalheim", "Berglia", "Grusmoen"]
        self.adj = ["Stødig", "Solid", "Trygg", "Sterk", "Presis", "Stabil", "Effektiv", "Robust", "Rask"]
        self.industry = ["Anlegg", "Transport", "Maskin", "Entreprenør", "Logistikk", "Service", "Kran", "Drift"]

        # --- Silly pools ---
        # Real public figures + pop culture-ish (for “Donald Trump Transport AS” style)
        self.celeb = [
            "Donald Trump", "Elon Musk", "Taylor Swift", "David Attenborough", "Gordon Ramsay",
            "Keanu Reeves", "Dolly Parton", "Snoop Dogg", "Mr Bean", "Sherlock Holmes",
        ]

        # Norwegian-flavored silly names / nicknames (safe + game-y)
        self.nor_silly = [
            "Turbo-Tor", "Kjetting-Kjell", "Grus-Per", "Spade-Svein", "Dumper-Dag",
            "Bøtte-Bjarne", "Støv-Stine", "Skuffe-Sigurd", "Maskin-Mona", "Kran-Kåre",
        ]

        # Absurd-but-plausible company starters
        self.silly_prefix = [
            "Kongen av", "Dronninga av", "Raske", "Sinte", "Litt For", "Altfor", "Helt",
            "Nesten", "100%", "Null Stress", "Full", "Maks", "Ultra",
        ]

        self.silly_nouns = [
            "Graving", "Grus", "Jord", "Stein", "Kjetting", "Skuffe", "Bøtte", "Lasset", "Løft", "Dumping"
        ]

        self.silly_suffix_words = [
            "og Sånt", "med Stil", "uten Plan", "for Folk", "Deluxe", "på Budgett", "i Motbakke"
        ]

    # ---------------- public API ----------------
    def generate(self) -> str:
        if self.rng.random() < self.silly_weight:
            base = self._silly_base()
        else:
            base = self._normal_base()

        name = self._finalize(base)
        return name

    def generate_unique(self, used: Optional[Set[str]] = None) -> str:
        used = used or set()
        for _ in range(1000):
            n = self.generate()
            if n not in used:
                return n
        raise RuntimeError("Couldn't generate a unique name. Add more words/patterns or increase max_len.")

    def generate_batch(self, n: int, unique: bool = True, used: Optional[Set[str]] = None) -> List[str]:
        out: List[str] = []
        used = used or set()
        for _ in range(n):
            name = self.generate_unique(used) if unique else self.generate()
            out.append(name)
            used.add(name)
        return out

    # ---------------- patterns ----------------
    def _normal_base(self) -> str:
        patterns = [
            lambda: f"{self.pick(self.terrain)} {self.pick(self.industry)}",
            lambda: f"{self.pick(self.geoish)} {self.pick(self.industry)}",
            lambda: f"{self.pick(self.adj)} {self.pick(self.industry)}",
            lambda: f"{self.pick(self.adj)} {self.pick(self.terrain)} {self.pick(self.industry)}",
            lambda: f"{self.pick(self.terrain)}{self.pick(self.industry)}",  # compound
        ]
        return self.clean(self.rng.choice(patterns)())

    def _silly_base(self) -> str:
        industry = self.pick(self.industry)

        patterns = [
            # Donald Trump Transport
            lambda: f"{self.pick(self.celeb)} {industry}",
            # Turbo-Tor Anlegg
            lambda: f"{self.pick(self.nor_silly)} {industry}",
            # Kongen av Grus Transport
            lambda: f"{self.pick(self.silly_prefix)} {self.pick(self.silly_nouns)} {industry}",
            # Full Graving og Sånt Maskin
            lambda: f"{self.pick(self.silly_prefix)} {self.pick(self.silly_nouns)} {self.pick(self.silly_suffix_words)} {industry}",
            # Nesten 100% Fjell Transport (still semi-Norwegian)
            lambda: f"{self.pick(self.silly_prefix)} {self.pick(self.terrain)} {industry}",
        ]
        base = self.clean(self.rng.choice(patterns)())

        return base

    # ---------------- helpers ----------------
    def pick(self, items):
        return self.rng.choice(items)

    def clean(self, s: str) -> str:
        return re.sub(r"\s+", " ", s).strip()

    def _finalize(self, base: str) -> str:
        name = f"{base} {self.suffix}".strip()
        name = self.clean(name)
        return name[: self.max_len].rstrip()


class FunnyTruckNameGenerator:
    """
    Generates silly / fun truck names.
    Examples:
      - Big Bertha
      - Donald Dump
      - Rusty Thunder
      - The Tax Evader
      - Bjørns Dårlige Valg
    """

    def __init__(self, seed: Optional[int] = None):
        self.rng = random.Random(seed)

        # Classic truck-style names
        self.classic = [
            "Big Bertha", "Iron Beast", "Old Faithful", "Rusty Queen",
            "Blue Thunder", "Red Rocket", "The Workhorse", "Gravel King",
            "Mud Monster", "Diesel Dream"
        ]

        # Funny / stupid human names
        self.people = [
            "Donald Trump", "Elon Musk", "Mr Bean", "Gordon Ramsay",
            "Bjørn", "Kåre", "Rune", "Svein", "Odd", "Per"
        ]

        # Nickname modifiers
        self.nick = [
            "Turbo", "Rusty", "Angry", "Sleepy", "Grumpy",
            "Lucky", "Unlucky", "Dirty", "Sneaky", "Heavy"
        ]

        # Objects / concepts
        self.things = [
            "Thunder", "Gravel", "Mud", "Steel", "Diesel",
            "Tax Bill", "Overtime", "Debt", "Chaos", "Regret"
        ]

        # Sentences / meme names
        self.sentences = [
            "Still Running",
            "Barely Legal",
            "Ask the Boss",
            "Not My Problem",
            "Company Property",
            "On Loan",
            "Paid in Cash",
            "Probably Fine",
            "Trust Me"
        ]

        # Norwegian-flavored chaos
        self.norwegian = [
            "Bjørns Stolthet",
            "Kåres Siste Sjans",
            "Rett Før Konkurs",
            "Ikke Min Feil",
            "Full Last",
            "Null Stress",
            "Arbeidsulykke"
        ]

    def pick(self, items):
        return self.rng.choice(items)

    # ------------------
    def generate(self) -> str:
        patterns = [
            # Big Bertha
            lambda: self.pick(self.classic),

            # Turbo Bjørn
            lambda: f"{self.pick(self.nick)} {self.pick(self.people)}",

            # Rusty Thunder
            lambda: f"{self.pick(self.nick)} {self.pick(self.things)}",

            # Donald Trump (yes, just the name)
            lambda: self.pick(self.people),

            # The Tax Evader
            lambda: f"The {self.pick(self.things)}",

            # Bjørns Stolthet
            lambda: self.pick(self.norwegian),

            # Barely Legal
            lambda: self.pick(self.sentences),

            # The Rusty Tax Bill
            lambda: f"The {self.pick(self.nick)} {self.pick(self.things)}",
        ]

        return self.rng.choice(patterns)()

    def generate_unique(self, used: Optional[Set[str]] = None) -> str:
        used = used or set()
        for _ in range(500):
            name = self.generate()
            if name not in used:
                return name
        raise RuntimeError("Could not generate unique truck name")

    def generate_batch(self, n: int, unique: bool = True) -> List[str]:
        out = []
        used = set()
        for _ in range(n):
            name = self.generate_unique(used) if unique else self.generate()
            out.append(name)
            used.add(name)
        return out


if __name__ == "__main__":
    silly_wight = random.uniform(0, 1)
    print(f'Silly weight: {silly_wight:.2f}')
    seed = random.randint(0, 100000000000)
    print(f'Seed: {seed}')
    company = NorwegianFunnyCompanyNameGen(seed=seed, silly_weight=silly_wight).generate()
    truck = FunnyTruckNameGenerator(seed=seed).generate()
    print(company)
    print(truck)
