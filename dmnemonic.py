#!/usr/bin/env python3
# dmnemonic — Algorand keys in the dmnemonic and demonic tongues
# Copyright (C) 2026 Professor Codephreak and the cypherpunk4096 contributors
# SPDX-License-Identifier: MIT
# Backend component, MIT licensed; see LICENSE-MIT.
"""
dmnemonic — a standalone, stdlib-only Algorand mnemonic forge with two tongues.

  * dmnemonic  — the *decentralized* mnemonic: the standard Algorand 25-word
                 phrase (BIP-39 English list, Algorand packing) plus "coven"
                 sharding, a k-of-n Shamir split so no single holder owns the key.
  * demonic    — the same key, spoken in the Grimoire lexicon: 2048 summoning
                 words built from Old Irish / Welsh / Gaulish roots and
                 Enochian, Goetic and alchemical names.
  * luv        — the same key in 2048 words of abundance and sharing.
  * hellfire   — the same key in 4096 words, with a longer checksum.

The demonic and luv tongues map 1:1 onto Algorand's 11-bit word indices, so such a phrase is
just a re-skin of a real Algorand account: translate it back and any Algorand
wallet will accept it.

Quantum mode forges an Algorand native post-quantum master phrase (consensus
v42, Falcon-1024 scheme "f1"): 25 words of 256-bit entropy, from which go-algorand
derives the Falcon seed as SHA-512/256("PQK" || "f1" || entropy). The PQ address
needs Falcon key generation, done by the small Go helper in tools/pqaddr.

A wallet file ("dmnemonic-wallet" version 1) keeps one key sealed under a password:
PBKDF2-HMAC-SHA-512, then AES-256-GCM. The page writes and opens the same file.

No dependencies. Ed25519, Shamir-over-GF(256) and AES-256-GCM are implemented below.
"""
import argparse
import base64
import getpass
import hashlib
import hmac
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import unicodedata

# ---------------------------------------------------------------------------
# Lexicons
# ---------------------------------------------------------------------------

ALGORAND_WORDS = """
abandon ability able about above absent absorb abstract absurd abuse access accident account accuse achieve acid
acoustic acquire across act action actor actress actual adapt add addict address adjust admit adult advance
advice aerobic affair afford afraid again age agent agree ahead aim air airport aisle alarm album
alcohol alert alien all alley allow almost alone alpha already also alter always amateur amazing among
amount amused analyst anchor ancient anger angle angry animal ankle announce annual another answer antenna antique
anxiety any apart apology appear apple approve april arch arctic area arena argue arm armed armor
army around arrange arrest arrive arrow art artefact artist artwork ask aspect assault asset assist assume
asthma athlete atom attack attend attitude attract auction audit august aunt author auto autumn average avocado
avoid awake aware away awesome awful awkward axis baby bachelor bacon badge bag balance balcony ball
bamboo banana banner bar barely bargain barrel base basic basket battle beach bean beauty because become
beef before begin behave behind believe below belt bench benefit best betray better between beyond bicycle
bid bike bind biology bird birth bitter black blade blame blanket blast bleak bless blind blood
blossom blouse blue blur blush board boat body boil bomb bone bonus book boost border boring
borrow boss bottom bounce box boy bracket brain brand brass brave bread breeze brick bridge brief
bright bring brisk broccoli broken bronze broom brother brown brush bubble buddy budget buffalo build bulb
bulk bullet bundle bunker burden burger burst bus business busy butter buyer buzz cabbage cabin cable
cactus cage cake call calm camera camp can canal cancel candy cannon canoe canvas canyon capable
capital captain car carbon card cargo carpet carry cart case cash casino castle casual cat catalog
catch category cattle caught cause caution cave ceiling celery cement census century cereal certain chair chalk
champion change chaos chapter charge chase chat cheap check cheese chef cherry chest chicken chief child
chimney choice choose chronic chuckle chunk churn cigar cinnamon circle citizen city civil claim clap clarify
claw clay clean clerk clever click client cliff climb clinic clip clock clog close cloth cloud
clown club clump cluster clutch coach coast coconut code coffee coil coin collect color column combine
come comfort comic common company concert conduct confirm congress connect consider control convince cook cool copper
copy coral core corn correct cost cotton couch country couple course cousin cover coyote crack cradle
craft cram crane crash crater crawl crazy cream credit creek crew cricket crime crisp critic crop
cross crouch crowd crucial cruel cruise crumble crunch crush cry crystal cube culture cup cupboard curious
current curtain curve cushion custom cute cycle dad damage damp dance danger daring dash daughter dawn
day deal debate debris decade december decide decline decorate decrease deer defense define defy degree delay
deliver demand demise denial dentist deny depart depend deposit depth deputy derive describe desert design desk
despair destroy detail detect develop device devote diagram dial diamond diary dice diesel diet differ digital
dignity dilemma dinner dinosaur direct dirt disagree discover disease dish dismiss disorder display distance divert divide
divorce dizzy doctor document dog doll dolphin domain donate donkey donor door dose double dove draft
dragon drama drastic draw dream dress drift drill drink drip drive drop drum dry duck dumb
dune during dust dutch duty dwarf dynamic eager eagle early earn earth easily east easy echo
ecology economy edge edit educate effort egg eight either elbow elder electric elegant element elephant elevator
elite else embark embody embrace emerge emotion employ empower empty enable enact end endless endorse enemy
energy enforce engage engine enhance enjoy enlist enough enrich enroll ensure enter entire entry envelope episode
equal equip era erase erode erosion error erupt escape essay essence estate eternal ethics evidence evil
evoke evolve exact example excess exchange excite exclude excuse execute exercise exhaust exhibit exile exist exit
exotic expand expect expire explain expose express extend extra eye eyebrow fabric face faculty fade faint
faith fall false fame family famous fan fancy fantasy farm fashion fat fatal father fatigue fault
favorite feature february federal fee feed feel female fence festival fetch fever few fiber fiction field
figure file film filter final find fine finger finish fire firm first fiscal fish fit fitness
fix flag flame flash flat flavor flee flight flip float flock floor flower fluid flush fly
foam focus fog foil fold follow food foot force forest forget fork fortune forum forward fossil
foster found fox fragile frame frequent fresh friend fringe frog front frost frown frozen fruit fuel
fun funny furnace fury future gadget gain galaxy gallery game gap garage garbage garden garlic garment
gas gasp gate gather gauge gaze general genius genre gentle genuine gesture ghost giant gift giggle
ginger giraffe girl give glad glance glare glass glide glimpse globe gloom glory glove glow glue
goat goddess gold good goose gorilla gospel gossip govern gown grab grace grain grant grape grass
gravity great green grid grief grit grocery group grow grunt guard guess guide guilt guitar gun
gym habit hair half hammer hamster hand happy harbor hard harsh harvest hat have hawk hazard
head health heart heavy hedgehog height hello helmet help hen hero hidden high hill hint hip
hire history hobby hockey hold hole holiday hollow home honey hood hope horn horror horse hospital
host hotel hour hover hub huge human humble humor hundred hungry hunt hurdle hurry hurt husband
hybrid ice icon idea identify idle ignore ill illegal illness image imitate immense immune impact impose
improve impulse inch include income increase index indicate indoor industry infant inflict inform inhale inherit initial
inject injury inmate inner innocent input inquiry insane insect inside inspire install intact interest into invest
invite involve iron island isolate issue item ivory jacket jaguar jar jazz jealous jeans jelly jewel
job join joke journey joy judge juice jump jungle junior junk just kangaroo keen keep ketchup
key kick kid kidney kind kingdom kiss kit kitchen kite kitten kiwi knee knife knock know
lab label labor ladder lady lake lamp language laptop large later latin laugh laundry lava law
lawn lawsuit layer lazy leader leaf learn leave lecture left leg legal legend leisure lemon lend
length lens leopard lesson letter level liar liberty library license life lift light like limb limit
link lion liquid list little live lizard load loan lobster local lock logic lonely long loop
lottery loud lounge love loyal lucky luggage lumber lunar lunch luxury lyrics machine mad magic magnet
maid mail main major make mammal man manage mandate mango mansion manual maple marble march margin
marine market marriage mask mass master match material math matrix matter maximum maze meadow mean measure
meat mechanic medal media melody melt member memory mention menu mercy merge merit merry mesh message
metal method middle midnight milk million mimic mind minimum minor minute miracle mirror misery miss mistake
mix mixed mixture mobile model modify mom moment monitor monkey monster month moon moral more morning
mosquito mother motion motor mountain mouse move movie much muffin mule multiply muscle museum mushroom music
must mutual myself mystery myth naive name napkin narrow nasty nation nature near neck need negative
neglect neither nephew nerve nest net network neutral never news next nice night noble noise nominee
noodle normal north nose notable note nothing notice novel now nuclear number nurse nut oak obey
object oblige obscure observe obtain obvious occur ocean october odor off offer office often oil okay
old olive olympic omit once one onion online only open opera opinion oppose option orange orbit
orchard order ordinary organ orient original orphan ostrich other outdoor outer output outside oval oven over
own owner oxygen oyster ozone pact paddle page pair palace palm panda panel panic panther paper
parade parent park parrot party pass patch path patient patrol pattern pause pave payment peace peanut
pear peasant pelican pen penalty pencil people pepper perfect permit person pet phone photo phrase physical
piano picnic picture piece pig pigeon pill pilot pink pioneer pipe pistol pitch pizza place planet
plastic plate play please pledge pluck plug plunge poem poet point polar pole police pond pony
pool popular portion position possible post potato pottery poverty powder power practice praise predict prefer prepare
present pretty prevent price pride primary print priority prison private prize problem process produce profit program
project promote proof property prosper protect proud provide public pudding pull pulp pulse pumpkin punch pupil
puppy purchase purity purpose purse push put puzzle pyramid quality quantum quarter question quick quit quiz
quote rabbit raccoon race rack radar radio rail rain raise rally ramp ranch random range rapid
rare rate rather raven raw razor ready real reason rebel rebuild recall receive recipe record recycle
reduce reflect reform refuse region regret regular reject relax release relief rely remain remember remind remove
render renew rent reopen repair repeat replace report require rescue resemble resist resource response result retire
retreat return reunion reveal review reward rhythm rib ribbon rice rich ride ridge rifle right rigid
ring riot ripple risk ritual rival river road roast robot robust rocket romance roof rookie room
rose rotate rough round route royal rubber rude rug rule run runway rural sad saddle sadness
safe sail salad salmon salon salt salute same sample sand satisfy satoshi sauce sausage save say
scale scan scare scatter scene scheme school science scissors scorpion scout scrap screen script scrub sea
search season seat second secret section security seed seek segment select sell seminar senior sense sentence
series service session settle setup seven shadow shaft shallow share shed shell sheriff shield shift shine
ship shiver shock shoe shoot shop short shoulder shove shrimp shrug shuffle shy sibling sick side
siege sight sign silent silk silly silver similar simple since sing siren sister situate six size
skate sketch ski skill skin skirt skull slab slam sleep slender slice slide slight slim slogan
slot slow slush small smart smile smoke smooth snack snake snap sniff snow soap soccer social
sock soda soft solar soldier solid solution solve someone song soon sorry sort soul sound soup
source south space spare spatial spawn speak special speed spell spend sphere spice spider spike spin
spirit split spoil sponsor spoon sport spot spray spread spring spy square squeeze squirrel stable stadium
staff stage stairs stamp stand start state stay steak steel stem step stereo stick still sting
stock stomach stone stool story stove strategy street strike strong struggle student stuff stumble style subject
submit subway success such sudden suffer sugar suggest suit summer sun sunny sunset super supply supreme
sure surface surge surprise surround survey suspect sustain swallow swamp swap swarm swear sweet swift swim
swing switch sword symbol symptom syrup system table tackle tag tail talent talk tank tape target
task taste tattoo taxi teach team tell ten tenant tennis tent term test text thank that
theme then theory there they thing this thought three thrive throw thumb thunder ticket tide tiger
tilt timber time tiny tip tired tissue title toast tobacco today toddler toe together toilet token
tomato tomorrow tone tongue tonight tool tooth top topic topple torch tornado tortoise toss total tourist
toward tower town toy track trade traffic tragic train transfer trap trash travel tray treat tree
trend trial tribe trick trigger trim trip trophy trouble truck true truly trumpet trust truth try
tube tuition tumble tuna tunnel turkey turn turtle twelve twenty twice twin twist two type typical
ugly umbrella unable unaware uncle uncover under undo unfair unfold unhappy uniform unique unit universe unknown
unlock until unusual unveil update upgrade uphold upon upper upset urban urge usage use used useful
useless usual utility vacant vacuum vague valid valley valve van vanish vapor various vast vault vehicle
velvet vendor venture venue verb verify version very vessel veteran viable vibrant vicious victory video view
village vintage violin virtual virus visa visit visual vital vivid vocal voice void volcano volume vote
voyage wage wagon wait walk wall walnut want warfare warm warrior wash wasp waste water wave
way wealth weapon wear weasel weather web wedding weekend weird welcome west wet whale what wheat
wheel when where whip whisper wide width wife wild will win window wine wing wink winner
winter wire wisdom wise wish witness wolf woman wonder wood wool word work world worry worth
wrap wreck wrestle wrist write wrong yard year yellow you young youth zebra zero zone zoo
""".split()

# 64 roots (6 high bits of the 11-bit index) — accents stripped, some shortened.
ROOTS = [
    # Old Irish / Gaelic / Welsh / Gaulish
    ("draoi", "druid"), ("sidhe", "folk of the mounds"), ("ogam", "tree-script"),
    ("samhain", "summer's end"), ("beltan", "bright fire"), ("imbolc", "ewe's milk feast"),
    ("lugh", "the many-skilled"), ("brigid", "the exalted"), ("morrigan", "phantom queen"),
    ("dagda", "the good god"), ("nuada", "silver hand"), ("manann", "lord of the sea"),
    ("cernun", "the horned one"), ("badb", "battle crow"), ("macha", "sovereignty"),
    ("fiach", "raven"), ("dubh", "black"), ("geis", "sacred taboo"),
    ("tuath", "the people"), ("annwn", "the otherworld"), ("awen", "flowing spirit"),
    ("nemeton", "sacred grove"), ("fili", "seer-poet"), ("imbas", "illumination"),
    ("cailleach", "veiled hag"), ("caoin", "keening"), ("ceo", "mist"),
    ("anam", "soul"), ("slua", "host of the dead"), ("fomor", "giants below the sea"),
    ("ailm", "fir (ogham A)"), ("uath", "hawthorn (ogham H)"),
    # Enochian / Goetic / Hermetic / alchemical
    ("zorge", "be friendly (Enochian)"), ("madriax", "the heavens (Enochian)"),
    ("vorsg", "over you (Enochian)"), ("goho", "thus says (Enochian)"),
    ("zacar", "move! (Enochian)"), ("iad", "god (Enochian)"),
    ("babalon", "the scarlet woman"), ("hekas", "be far, profane ones"),
    ("abrax", "Abraxas"), ("agla", "AGLA, the notariqon"),
    ("tetra", "the four letters"), ("sigil", "seal"), ("goetia", "the howling art"),
    ("azoth", "universal solvent"), ("lumen", "light"), ("nox", "night"),
    ("umbra", "shadow"), ("aether", "fifth element"), ("ourob", "tail-devourer"),
    ("thelema", "will"), ("athame", "ritual blade"), ("nigredo", "the blackening"),
    ("albedo", "the whitening"), ("rubedo", "the reddening"), ("sephir", "emanation"),
    ("qliph", "the husks"), ("paimon", "a king of the Goetia"),
    ("vassago", "prince of finding (Goetia)"), ("astaroth", "duke of secrets (Goetia)"),
    ("belial", "the worthless one (Goetia)"), ("bael", "first king (Goetia)"),
    ("lilit", "night spirit"),
]

# 32 endings (5 low bits). Gaelic where real, otherwise invocatory.
SUFFIXES = [
    ("mor", "great"), ("nach", "invocatory"), ("roth", "wheel"), ("zael", "angelic ending"),
    ("thar", "beyond"), ("dun", "fortress"), ("vex", "invocatory"), ("kiel", "angelic ending"),
    ("gal", "valour"), ("bal", "place (from baile)"), ("cor", "circle"), ("drim", "ridge"),
    ("finn", "bright"), ("goth", "voice (from guth)"), ("hael", "angelic ending"), ("lir", "sea"),
    ("mael", "devotee"), ("neth", "invocatory"), ("pra", "invocatory"), ("quor", "invocatory"),
    ("rin", "secret (from rún)"), ("sul", "eye (from súil)"), ("tor", "tower"), ("vash", "invocatory"),
    ("wyr", "fate (Old English wyrd)"), ("xas", "invocatory"), ("yth", "invocatory"), ("zor", "invocatory"),
    ("carn", "cairn"), ("loch", "lake"), ("seth", "invocatory"), ("fael", "angelic ending"),
]

GRIMOIRE_WORDS = [r + s for r, _ in ROOTS for s, _ in SUFFIXES]

# The hellfire tongue: a third wordlist over the same numbers. 64 roots, each a name of the place of the dead,
# its fire, its keepers or its rivers, taken from the sacred texts of many traditions (the source is in the
# gloss); 64 endings, plain dictionary words of fire. Spellings are plain a-z, some shortened. See docs/HELLFIRE.md.
HELL_ROOTS = [
    # Hebrew Bible, New Testament, 1 Enoch
    ("gehenna", "valley of fire (Matthew 5:22)"), ("sheol", "the grave (Hebrew Bible)"),
    ("hades", "the unseen realm (Greek New Testament)"), ("tartarus", "the deep pit (2 Peter 2:4)"),
    ("abaddon", "destruction (Job 26:6; Revelation 9:11)"), ("tophet", "the burning place (Isaiah 30:33; Jeremiah 7:31)"),
    ("hinnom", "the valley (Joshua 15:8; Jeremiah 7:31)"), ("apollyon", "the destroyer (Revelation 9:11)"),
    ("abyssos", "the bottomless (Revelation 9:1)"), ("theion", "brimstone (Revelation 21:8)"),
    ("gophrit", "brimstone (Genesis 19:24)"), ("seraph", "burning one (Isaiah 6:2)"),
    ("molech", "to whom children passed through fire (Leviticus 18:21)"), ("azazel", "of the wilderness goat (Leviticus 16:8)"),
    ("rephaim", "shades of the dead (Isaiah 14:9)"), ("dudael", "desert prison of Azazel (1 Enoch 10:4)"),
    # Quran
    ("jahannam", "hell (Quran)"), ("saqar", "the scorching (Quran 74:26)"), ("hutama", "the crusher (Quran 104:4)"),
    ("laza", "the blazing flame (Quran 70:15)"), ("sair", "the blaze (Quran 67:5)"), ("jahim", "the fierce fire (Quran)"),
    ("hawiya", "the abyss (Quran 101:9)"), ("zaqqum", "the tree of hell (Quran 37:62)"),
    ("malik", "keeper of hell (Quran 43:77)"), ("zabaniya", "the guards of hell (Quran 96:18)"),
    ("iblis", "the despairing one (Quran)"), ("sijjin", "the record of the wicked (Quran 83:7)"),
    ("barzakh", "the barrier after death (Quran 23:100)"),
    # Vedas, Puranas, Pali Canon and Buddhist sutras
    ("naraka", "hell (Hindu and Buddhist texts)"), ("avici", "the uninterrupted hell (Buddhist sutras)"),
    ("raurava", "the hell of screaming (Puranas; Buddhist sutras)"), ("tamisra", "the hell of darkness (Bhagavata Purana 5.26)"),
    ("kumbhi", "the cooking-pot hell, Kumbhipaka (Bhagavata Purana 5.26)"), ("yama", "lord of the dead (Rig Veda; Katha Upanishad)"),
    ("agni", "fire (Rig Veda)"), ("patala", "the netherworld (Puranas)"), ("niraya", "hell (Pali Canon)"),
    ("tapana", "the heating hell (Buddhist sutras)"), ("mara", "the tempter (Pali Canon)"),
    ("preta", "hungry ghost (Buddhist and Hindu texts)"), ("vaitar", "river of hell, Vaitarani (Garuda Purana)"),
    # Avesta and Zoroastrian texts
    ("duzakh", "hell (Zoroastrian texts)"), ("druj", "the lie (Avesta)"), ("ahriman", "the hostile spirit (Zoroastrian texts)"),
    ("atar", "holy fire (Avesta)"), ("chinvat", "the bridge of judgment (Avesta)"),
    # Egypt and Mesopotamia
    ("duat", "the underworld (Book of the Dead)"), ("ammit", "devourer of the dead (Book of the Dead)"),
    ("apep", "serpent of chaos (Egyptian funerary texts)"), ("irkalla", "land of no return (Descent of Ishtar)"),
    ("kur", "the netherworld (Sumerian texts)"), ("eresh", "queen of the great below, Ereshkigal (Descent of Inanna)"),
    ("nergal", "lord of the underworld (2 Kings 17:30; Mesopotamian texts)"),
    # China, Japan, the Maya and the Aztecs, the Norse
    ("diyu", "earth prison (Chinese Buddhist and Taoist texts)"), ("yomi", "land of the dead (Kojiki)"),
    ("jigoku", "hell (Japanese Buddhist texts)"), ("xibalba", "place of fear (Popol Vuh)"),
    ("mictlan", "place of the dead (Aztec codices)"), ("niflhel", "misty hell (Poetic Edda)"),
    ("muspell", "realm of fire (Eddas)"), ("nastrond", "corpse shore (Voluspa)"),
    ("surtr", "the black one with the flaming sword (Voluspa)"),
    # blessed_are_the_bytes (github.com/Professor-Codephreak/blessed_are_the_bytes, CC0)
    ("devnull", "/dev/null, whither the rebels went down alive (blessed_are_the_bytes, Digital Numbers)"),
]
HELL_ENDINGS = [
    ("ash", "ash"), ("brand", "brand"), ("char", "char"), ("cinder", "cinder"), ("ember", "ember"), ("flame", "flame"),
    ("flare", "flare"), ("forge", "forge"), ("fume", "fume"), ("glow", "glow"), ("pyre", "pyre"), ("scorch", "scorch"),
    ("sear", "sear"), ("smoke", "smoke"), ("spark", "spark"), ("torch", "torch"), ("blaze", "blaze"), ("burn", "burn"),
    ("coal", "coal"), ("kiln", "kiln"), ("soot", "soot"), ("tinder", "tinder"), ("wick", "wick"), ("flint", "flint"),
    ("lava", "lava"), ("magma", "magma"), ("molten", "molten"), ("singe", "singe"), ("smolder", "smolder"),
    ("scald", "scald"), ("furnace", "furnace"), ("inferno", "inferno"),
    # the second 32: with them the tongue has 64 x 64 = 4096 words, 12 bits a word
    ("kindle", "kindle"), ("ignite", "ignite"), ("bonfire", "bonfire"), ("beacon", "beacon"), ("lantern", "lantern"),
    ("candle", "candle"), ("hearth", "hearth"), ("oven", "oven"), ("crucible", "crucible"), ("anvil", "anvil"),
    ("bellows", "bellows"), ("sulfur", "sulfur"), ("pitch", "pitch"), ("steam", "steam"), ("vapor", "vapor"),
    ("haze", "haze"), ("flash", "flash"), ("blast", "blast"), ("flicker", "flicker"), ("gleam", "gleam"),
    ("glare", "glare"), ("sizzle", "sizzle"), ("crackle", "crackle"), ("roast", "roast"), ("broil", "broil"),
    ("brazier", "brazier"), ("censer", "censer"), ("incense", "incense"), ("wildfire", "wildfire"), ("comet", "comet"),
    ("meteor", "meteor"), ("obsidian", "obsidian"),
]
HELLFIRE_WORDS = [r + s for r, _ in HELL_ROOTS for s, _ in HELL_ENDINGS]


# The LUV tongue: abundance and sharing, 64 roots x 32 endings = 2048 words, 11 bits a word like the grimoire, so a
# LUV phrase is the same 25 numbers as the wallet phrase. Spellings are plain a-z. See docs/LUV.md.
LUV_ROOTS = [
    ("shamba", "the farm (Swahili)"), ("upendo", "love (Swahili)"), ("furaha", "joy (Swahili)"),
    ("asante", "thanks (Swahili)"), ("baraka", "blessing (Swahili)"), ("neema", "grace (Swahili)"),
    ("amani", "peace (Swahili)"), ("rafiki", "friend (Swahili)"), ("pamoja", "together (Swahili)"),
    ("zawadi", "gift (Swahili)"), ("mavuno", "harvest (Swahili)"), ("utajiri", "riches (Swahili)"),
    ("karibu", "welcome (Swahili)"), ("tumaini", "hope (Swahili)"), ("jamii", "community (Swahili)"),
    ("ubuntu", "I am because we are (Nguni)"), ("harambee", "pulling together (Swahili)"), ("abundant", "abundant"),
    ("bounty", "bounty"), ("plenty", "plenty"), ("lavish", "lavish"), ("treasure", "treasure"),
    ("fortune", "fortune"), ("prosper", "prosper"), ("flourish", "flourish"), ("overflow", "overflow"),
    ("cornucopia", "horn of plenty"), ("granary", "the full store"), ("orchard", "orchard"), ("meadow", "meadow"),
    ("nectar", "nectar"), ("honey", "honey"), ("blossom", "blossom"), ("petal", "petal"), ("sonnet", "sonnet"),
    ("serenade", "serenade"), ("cherish", "cherish"), ("adore", "adore"), ("beloved", "beloved"),
    ("darling", "darling"), ("sweet", "sweet"), ("embrace", "embrace"), ("kindred", "kindred"),
    ("devoted", "devoted"), ("tender", "tender"), ("radiant", "radiant"), ("sunrise", "sunrise"),
    ("rainbow", "rainbow"), ("starlit", "starlit"), ("timeless", "timeless"), ("eternal", "eternal"),
    ("infinite", "infinite"), ("jubilee", "jubilee"), ("grateful", "grateful"), ("generous", "generous"),
    ("giving", "giving"), ("sharing", "sharing"), ("caring", "caring"), ("reflect", "reflect"),
    ("gesture", "the gesture"), ("droplet", "droplet"), ("cascade", "cascade"), ("collect", "collect"),
    ("precious", "precious"),
]
LUV_ENDINGS = [(w, w) for w in (
    "luv heart bloom seed root rain river well spring song dance light dawn gold pearl jewel "
    "crown gift feast bread wine hand home haven path bridge circle promise vow kiss wish field").split()]
LUV_WORDS = [r + s for r, _ in LUV_ROOTS for s, _ in LUV_ENDINGS]


def luv_gloss(index):
    return f"{LUV_ROOTS[index >> 5][1]} · {LUV_ENDINGS[index & 31][1]}"


def hell_gloss(index):
    return f"{HELL_ROOTS[index >> 6][1]} · {HELL_ENDINGS[index & 63][1]}"


def gloss(index):
    r, rg = ROOTS[index >> 5]
    s, sg = SUFFIXES[index & 31]
    return f"{rg} · {sg}"


class Lexicon:
    def __init__(self, name, words, prefix_min):
        assert len(words) in (2048, 4096) and len(set(words)) == len(words), name
        self.name, self.words = name, words
        self.bits = 11 if len(words) == 2048 else 12   # both write a key in 25 words; 4096 words leave 44 bits to check it
        self.index = {w: i for i, w in enumerate(words)}
        # Accept any unambiguous prefix of at least prefix_min letters.
        counts = {}
        for w in words:
            for n in range(prefix_min, len(w)):
                counts[w[:n]] = counts.get(w[:n], 0) + 1
        for i, w in enumerate(words):
            for n in range(prefix_min, len(w)):
                if counts[w[:n]] == 1 and w[:n] not in self.index:
                    self.index[w[:n]] = i

    def lookup(self, word):
        return self.index.get(word)

    def suggest(self, word):
        return min(self.words, key=lambda w: _levenshtein(word, w))


def _levenshtein(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


ALGORAND = Lexicon("dmnemonic", ALGORAND_WORDS, 4)
GRIMOIRE = Lexicon("demonic", GRIMOIRE_WORDS, 6)
HELLFIRE = Lexicon("hellfire", HELLFIRE_WORDS, 6)
LUV = Lexicon("luv", LUV_WORDS, 6)
LEXICONS = {"algorand": ALGORAND, "dmnemonic": ALGORAND, "grimoire": GRIMOIRE, "demonic": GRIMOIRE, "hellfire": HELLFIRE, "luv": LUV}
TONGUES = [ALGORAND, GRIMOIRE, HELLFIRE, LUV]   # a lexicon made from a corpus (--lexicon) is added to this at run time
assert not set(ALGORAND_WORDS) & set(GRIMOIRE_WORDS)
assert not set(HELLFIRE_WORDS) & (set(ALGORAND_WORDS) | set(GRIMOIRE_WORDS))
assert not set(LUV_WORDS) & (set(ALGORAND_WORDS) | set(GRIMOIRE_WORDS) | set(HELLFIRE_WORDS))

# What each word of a tongue means. The wallet words and a corpus have no meanings.
GLOSSES = {"demonic": gloss, "hellfire": hell_gloss, "luv": luv_gloss}


def lexicon_id(words):
    """What names a wordlist exactly: the SHA-256 of its words, one a line, in order."""
    return hashlib.sha256(("\n".join(words) + "\n").encode()).hexdigest()


# The hellfire wordlist is fixed for good: a phrase written in it must read the same in every later version.
HELLFIRE_ID = "661d30ed9304cad079971e4ed4b5bbe95605894dbe4303b14f4443bc5f71db93"
assert lexicon_id(HELLFIRE_WORDS) == HELLFIRE_ID, "the hellfire wordlist has changed"
# So is the LUV wordlist.
LUV_ID = "425d859608bfa0fe4be68ef0fca66b78f08b6954d3fc0f7625c69c676954942e"
assert lexicon_id(LUV_WORDS) == LUV_ID, "the LUV wordlist has changed"


def load_lexicon(path, name="corpus"):
    """A wordlist made by tools/hellfire.py: 4096 words (or 2048), one a line; lines starting # are notes.
    It becomes one more tongue. Its words may not be words of the tongues built in."""
    words = [w.strip() for w in open(path, encoding="utf-8") if w.strip() and not w.startswith("#")]
    if len(words) not in (2048, 4096) or len(set(words)) != len(words):
        raise PhraseError(f"{path}: a lexicon is 4096 (or 2048) different words, this has {len(set(words))}")
    clash = set(words) & (set(ALGORAND_WORDS) | set(GRIMOIRE_WORDS) | set(HELLFIRE_WORDS) | set(LUV_WORDS))
    if clash:
        raise PhraseError(f"{path}: {len(clash)} words are words of a built-in tongue, e.g. {sorted(clash)[0]}")
    lex = Lexicon(name, words, 4)
    LEXICONS[name] = lex
    TONGUES.append(lex)
    return lex

# ---------------------------------------------------------------------------
# Algorand mnemonic packing (identical to algosdk/mnemonic.py)
# ---------------------------------------------------------------------------


def sha512_256(data):
    return hashlib.new("sha512_256", data).digest()


def to_11_bit(data):
    buf = bits = 0
    out = []
    for b in data:
        buf |= b << bits
        bits += 8
        if bits >= 11:
            out.append(buf & 2047)
            buf >>= 11
            bits -= 11
    if bits:
        out.append(buf & 2047)
    return out


def from_11_bit(nums):
    buf = bits = 0
    out = bytearray()
    for n in nums:
        buf |= n << bits
        bits += 11
        while bits >= 8:
            out.append(buf & 255)
            buf >>= 8
            bits -= 8
    if bits:
        out.append(buf & 255)
    return bytes(out)


def checksum_index(data):
    return to_11_bit(sha512_256(data)[:2])[0]


# phrase kinds: word count -> (payload bytes, has coven header)
KINDS = {
    25: (32, False),  # Algorand ed25519 seed, or a PQ master phrase
    26: (32, True),   # coven shard of either
}

SEAL_VERSION = 1


class PhraseError(ValueError):
    pass


class Decoded(tuple):
    """What decode returns: (payload, header_or_None, lexicon), with one more fact beside it.
    legacy is True for the old 22/23-word hellfire form, which has an 8-bit check only: a wrong word passes
    about once in 256. The caller must say so and ask for the address to be compared."""
    legacy = False


def check_header(header):
    """A coven shard's header word: version (1) in the top bits, threshold - 1 in the middle four, the shard's
    number in the low four. coven_split never writes number 0 or threshold 1, and number 0 would let one shard
    dictate the whole bound key, so both are refused wherever a shard is read. Called by decode and coven_bind."""
    if header is None:
        return
    if not isinstance(header, int) or isinstance(header, bool) or header >> 8 != SEAL_VERSION:
        raise PhraseError("this shard has a seal version this tool does not read")
    if header & 15 < 1 or (header >> 4) & 15 < 1:
        raise PhraseError("not a coven shard: its first word gives no shard number or no threshold")


# The 4096-word phrase (a tongue of 4096 words, 12 bits a word): 25 words, as Algorand's is. The 256 bits of the key,
# then a 44-bit checksum (the first 44 bits of SHA-512/256 over the same bytes the Algorand phrase checks): 300 bits,
# read 12 at a time from the top. A coven shard has its header as one more word in front: 26. It is OUR format: no
# Algorand wallet reads it, and translate turns it into the dmnemonic that every wallet does.
# For one hour on 2026-12-24 the phrase was 22 words with an 8-bit checksum (23 for a shard). Those are still READ.
KINDS12 = {25: False, 26: True}
KINDS12_OLD = {22: False, 23: True}


def _check44(chk_data):
    return int.from_bytes(sha512_256(chk_data)[:6], "big") >> 4


def _encode12(payload, lex, header):
    if len(payload) != 32:
        raise PhraseError("the 4096-word phrase holds 32 bytes")
    chk_data = (header.to_bytes(2, "little") if header is not None else b"") + payload
    n = (int.from_bytes(payload, "big") << 44) | _check44(chk_data)
    nums = ([header] if header is not None else []) + [(n >> (12 * i)) & 4095 for i in range(24, -1, -1)]
    return [lex.words[x] for x in nums]


def _decode12(words, lex):
    nums = [lex.lookup(w) for w in words]
    old = len(words) in KINDS12_OLD
    header = nums.pop(0) if (KINDS12_OLD if old else KINDS12)[len(words)] else None
    n = 0
    for x in nums:
        n = (n << 12) | x
    if old:
        payload, chk = (n >> 8).to_bytes(32, "big"), n & 255
    else:
        payload, chk = (n >> 44).to_bytes(32, "big"), n & ((1 << 44) - 1)
    chk_data = (header.to_bytes(2, "little") if header is not None else b"") + payload
    if chk != (sha512_256(chk_data)[0] if old else _check44(chk_data)):
        raise PhraseError("checksum failed — a word is wrong or out of order")
    check_header(header)
    out = Decoded((payload, header, lex))
    out.legacy = old
    return out


def encode(payload, lex, header=None):
    if lex.bits == 12:
        return _encode12(payload, lex, header)
    nums = ([header] if header is not None else []) + to_11_bit(payload)
    chk_data = (header.to_bytes(2, "little") if header is not None else b"") + payload
    return [lex.words[n] for n in nums] + [lex.words[checksum_index(chk_data)]]


def detect_lexicon(words):
    for lex in TONGUES:
        if all(lex.lookup(w) is not None for w in words):
            return lex
    # Report against whichever tongue matched more words.
    best = max(TONGUES, key=lambda l: sum(l.lookup(w) is not None for w in words))
    bad = [w for w in words if best.lookup(w) is None]
    hints = ", ".join(f"'{w}' (did you mean '{best.suggest(w)}'?)" for w in bad)
    raise PhraseError(f"unknown {best.name} word(s): {hints}")


def decode(phrase):
    """Return (payload, header_or_None, lexicon), a Decoded: its .legacy says the old 22/23-word form was read.
    Commas, digits and dots are dropped first, as the page does, so the numbered layout this tool prints reads back."""
    words = re.sub(r"[,0-9.]+", " ", phrase.lower()).split()
    if len(words) not in KINDS and len(words) not in KINDS12_OLD:
        raise PhraseError(f"{len(words)} words — expected one of {sorted(KINDS)}")
    lex = detect_lexicon(words)
    if lex.bits != 12 and len(words) not in KINDS:
        raise PhraseError(f"{len(words)} words — a {lex.name} phrase has {sorted(KINDS)}")
    if lex.bits == 12:
        return _decode12(words, lex)
    nbytes, has_header = KINDS[len(words)]
    nums = [lex.lookup(w) for w in words]
    header = nums.pop(0) if has_header else None
    chk = nums.pop()
    raw = from_11_bit(nums)
    payload, extra = raw[:nbytes], raw[nbytes:]
    if any(extra):
        raise PhraseError("checksum failed (non-zero padding bits)")
    chk_data = (header.to_bytes(2, "little") if header is not None else b"") + payload
    if checksum_index(chk_data) != chk:
        raise PhraseError("checksum failed — a word is wrong or out of order")
    check_header(header)
    return Decoded((payload, header, lex))


# ---------------------------------------------------------------------------
# Ed25519 public key derivation (RFC 8032), extended coordinates
# ---------------------------------------------------------------------------

_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = -121665 * pow(121666, _P - 2, _P) % _P
_BX = 15112221349535400772501151409588531511454012693041857206046113283949847762202
_BY = 46316835694926478169428394003475163141307993866256225615783033603165251855960
_B = (_BX, _BY, 1, _BX * _BY % _P)


def _pt_add(p, q):
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % _P
    b = (y1 + x1) * (y2 + x2) % _P
    c = t1 * 2 * _D * t2 % _P
    d = z1 * 2 * z2 % _P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % _P, g * h % _P, f * g % _P, e * h % _P)


def _pt_mul(p, n):
    r = (0, 1, 1, 0)
    while n:
        if n & 1:
            r = _pt_add(r, p)
        p = _pt_add(p, p)
        n >>= 1
    return r


def ed25519_public_key(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    x, y, z, _ = _pt_mul(_B, a)
    zi = pow(z, _P - 2, _P)
    x, y = x * zi % _P, y * zi % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def algorand_address(pub):
    return base64.b32encode(pub + sha512_256(pub)[-4:]).decode().rstrip("=")


# ---------------------------------------------------------------------------
# Algorand native post-quantum accounts (go-algorand #6639, consensus v42)
# ---------------------------------------------------------------------------

PQ_SCHEME = b"f1"  # Falcon-1024, deterministic signing profile


def pq_falcon_seed(entropy):
    """cmd/algokey/pq_scheme.go derivePQKeySeed: SHA-512/256("PQK" || scheme || entropy)."""
    return sha512_256(b"PQK" + PQ_SCHEME + entropy)


def pq_helper():
    """Locate the pqaddr helper: $DMNEMONIC_PQADDR, tools/pqaddr/pqaddr, or PATH."""
    here = os.path.dirname(os.path.abspath(__file__))
    for cand in (os.environ.get("DMNEMONIC_PQADDR"), os.path.join(here, "tools", "pqaddr", "pqaddr"), shutil.which("pqaddr")):
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def pq_account(entropy):
    """Return the helper's JSON (address, salt, public-key hash) or None if it is not built.
    The entropy goes over stdin, never argv, so it stays out of the process list."""
    helper = pq_helper()
    if not helper:
        return None
    out = subprocess.run([helper], input=entropy.hex() + "\n", capture_output=True, text=True, timeout=60)
    if out.returncode != 0:
        raise PhraseError("pqaddr failed: " + out.stderr.strip())
    return json.loads(out.stdout)


# ---------------------------------------------------------------------------
# Coven: Shamir secret sharing over GF(256)
# ---------------------------------------------------------------------------

_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x ^= (_x << 1) ^ (0x11B if _x & 0x80 else 0)  # multiply by generator 3
    _x &= 0xFF
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gmul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _gdiv(a, b):
    return 0 if a == 0 else _EXP[_LOG[a] - _LOG[b] + 255]


def coven_split(secret, k, n, coeffs=None):
    """`coeffs` is only for test vectors; normal use draws them from the OS CSPRNG."""
    whole = lambda v: isinstance(v, int) and not isinstance(v, bool)
    if not (whole(k) and whole(n)) or not 2 <= k <= n <= 15:
        raise PhraseError("need whole numbers with 2 <= threshold <= shards <= 15")
    coeffs = coeffs or [secrets.token_bytes(len(secret)) for _ in range(k - 1)]
    if len(coeffs) != k - 1 or any(len(c) != len(secret) for c in coeffs):
        raise PhraseError("a threshold of k needs k - 1 coefficient rows, each as long as the secret")
    shards = []
    for x in range(1, n + 1):
        y = bytearray()
        for i, s in enumerate(secret):
            acc = 0
            for c in reversed(coeffs):  # Horner
                acc = _gmul(acc ^ c[i], x)
            y.append(acc ^ s)
        header = (SEAL_VERSION << 8) | ((k - 1) << 4) | x
        shards.append((header, bytes(y)))
    return shards


class Bound(bytes):
    """What coven_bind returns: the secret bytes, with one more fact beside them.
    unconfirmed is True when exactly k distinct shards were given: nothing then checks that they come from one
    split. Shards of two different splits give 32 bytes that are no one's key, with no error, so the caller must
    say that the address has to be compared with the one written down at split time.
    unconfirmed is False when more than k were given and every extra shard agrees with the first k."""
    unconfirmed = False


def coven_bind(shards):
    """shards: list of (header, y). Returns the secret, a Bound (bytes with .unconfirmed)."""
    shards = list(shards)
    if not shards:
        raise PhraseError("no shards given")
    for h, _ in shards:
        if h is None:
            raise PhraseError("not a shard: it has no header word")
        check_header(h)
    ks = {(h >> 4) & 15 for h, _ in shards}
    if len(ks) != 1:
        raise PhraseError("shards come from covens with different thresholds")
    if len({len(y) for _, y in shards}) != 1:
        raise PhraseError("shards are of different lengths")
    k = ks.pop() + 1
    xs = {}
    for h, y in shards:
        x = h & 15
        # the same shard given twice counts once; two different shards with one number cannot be from one coven
        if x in xs and bytes(xs[x]) != bytes(y):
            raise PhraseError(f"two different shards both say they are number {x} — they are not from the same coven")
        xs.setdefault(x, y)
    if len(xs) < k:
        raise PhraseError(f"this coven needs {k} distinct shards, got {len(xs)}")
    pts = sorted(xs.items())
    base = pts[:k]

    def at(x0):
        """The value at x0 of the polynomial through the first k shards: x0 = 0 is the secret."""
        out = bytearray()
        for i in range(len(base[0][1])):
            acc = 0
            for j, (xj, yj) in enumerate(base):
                num = den = 1
                for m, (xm, _) in enumerate(base):
                    if m != j:
                        num = _gmul(num, x0 ^ xm)
                        den = _gmul(den, xj ^ xm)
                acc ^= _gmul(yj[i], _gdiv(num, den))
            out.append(acc)
        return bytes(out)

    # Every surplus shard must lie on the same curve — catches a mixed coven when more than k are given.
    for x, y in pts[k:]:
        if at(x) != bytes(y):
            raise PhraseError("surplus shards disagree — they are not from the same coven")
    secret = Bound(at(0))
    secret.unconfirmed = len(pts) == k
    return secret


# ---------------------------------------------------------------------------
# AES-256-GCM in plain Python, for writing and opening wallet files with nothing installed.
# Slow and not constant-time: it handles one 32-byte key on the user's own machine, never a stream,
# and never answers a caller on a network. Checked against test cases 13 and 16 of the GCM specification
# (McGrew and Viega) in self_test, and against the browser's WebCrypto through the fixed wallet vector.
# ---------------------------------------------------------------------------

_AES_S = [0] * 256


def _aes_init():
    p = q = 1
    while True:
        p = p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)
        q ^= q << 1
        q ^= q << 2
        q ^= q << 4
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q ^ ((q << 1 | q >> 7) & 0xFF) ^ ((q << 2 | q >> 6) & 0xFF) ^ ((q << 3 | q >> 5) & 0xFF) ^ ((q << 4 | q >> 4) & 0xFF)
        _AES_S[p] = x ^ 0x63
        if p == 1:
            break
    _AES_S[0] = 0x63


_aes_init()


def _aes_x(b):
    return ((b << 1) ^ 0x1B) & 0xFF if b & 0x80 else b << 1


def _aes_expand(key):
    w = [list(key[i:i + 4]) for i in range(0, 32, 4)]
    rc = 1
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [_AES_S[t[1]] ^ rc, _AES_S[t[2]], _AES_S[t[3]], _AES_S[t[0]]]
            rc = _aes_x(rc)
        elif i % 8 == 4:
            t = [_AES_S[b] for b in t]
        w.append([a ^ b for a, b in zip(w[i - 8], t)])
    return [sum(w[r * 4:r * 4 + 4], []) for r in range(15)]


def _aes_block(rk, b):
    s = [x ^ k for x, k in zip(b, rk[0])]
    for r in range(1, 15):
        s = [_AES_S[x] for x in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]
        if r < 14:
            o = []
            for c in range(0, 16, 4):
                a = s[c:c + 4]
                t = a[0] ^ a[1] ^ a[2] ^ a[3]
                o += [a[i] ^ t ^ _aes_x(a[i] ^ a[(i + 1) % 4]) for i in range(4)]
            s = o
        s = [x ^ k for x, k in zip(s, rk[r])]
    return bytes(s)


def _gcm_mul(x, y):
    z = 0
    for i in range(127, -1, -1):
        if (y >> i) & 1:
            z ^= x
        x = (x >> 1) ^ (0xE1 << 120 if x & 1 else 0)
    return z


def _gcm_hash(h, aad, ct):
    pad = lambda d: d + bytes(-len(d) % 16)
    data = pad(aad) + pad(ct) + (len(aad) * 8).to_bytes(8, "big") + (len(ct) * 8).to_bytes(8, "big")
    y = 0
    for i in range(0, len(data), 16):
        y = _gcm_mul(y ^ int.from_bytes(data[i:i + 16], "big"), h)
    return y


def _gcm_ctr(rk, nonce, n0, data):
    out = bytearray()
    for i in range(0, len(data), 16):
        ks = _aes_block(rk, nonce + (n0 + i // 16).to_bytes(4, "big"))
        out += bytes(a ^ b for a, b in zip(data[i:i + 16], ks))
    return bytes(out)


def _gcm_tag(rk, nonce, aad, ct):
    h = int.from_bytes(_aes_block(rk, bytes(16)), "big")
    return (_gcm_hash(h, aad, ct) ^ int.from_bytes(_aes_block(rk, nonce + b"\0\0\0\1"), "big")).to_bytes(16, "big")


def aesgcm_seal(key, nonce, plain, aad=b""):
    """AES-256-GCM: returns the ciphertext with its 16-byte tag after it, as WebCrypto does."""
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("AES-256-GCM here takes a 32-byte key and a 12-byte nonce")
    rk = _aes_expand(key)
    ct = _gcm_ctr(rk, nonce, 2, plain)
    return ct + _gcm_tag(rk, nonce, aad, ct)


def aesgcm_open(key, nonce, sealed, aad=b""):
    """Returns the plain bytes, or raises ValueError when the tag does not match (nothing is returned then)."""
    if len(key) != 32 or len(nonce) != 12:
        raise ValueError("AES-256-GCM here takes a 32-byte key and a 12-byte nonce")
    if len(sealed) < 16:
        raise ValueError("too short to hold a tag")
    ct, tag = sealed[:-16], sealed[-16:]
    rk = _aes_expand(key)
    if not hmac.compare_digest(tag, _gcm_tag(rk, nonce, aad, ct)):
        raise ValueError("it does not open: the password is wrong, or the file was changed")
    return _gcm_ctr(rk, nonce, 2, ct)


# ---------------------------------------------------------------------------
# Wallet file: one key sealed under a password. Format "dmnemonic-wallet" version 1, the twin of src/wallet.js.
# PBKDF2-HMAC-SHA-512 (600,000 rounds, 16-byte salt) makes a 256-bit key; AES-256-GCM (12-byte nonce) seals the
# 32-byte seed. The kind, the address and the KDF settings are bound in as associated data, so a file whose label
# was edited does not open. The file is named <address>.dmnemonic-wallet.json.
# Limits, stated openly: a password seal is classical work. AES-256 keeps about 128 bits against Grover's search,
# and a weak password is weak either way: the file is only as strong as the password. PBKDF2 is not memory-hard.
# ---------------------------------------------------------------------------

WALLET_FORMAT, WALLET_VERSION, WALLET_ROUNDS = "dmnemonic-wallet", 1, 600000
WALLET_ROUNDS_MIN, WALLET_ROUNDS_MAX = 100000, 20000000
WALLET_PASSWORD_MIN = 12
WALLET_KINDS = {"algorand-ed25519": False, "algorand-falcon1024-master": True}   # kind -> is a PQ master phrase
_B64_RE = re.compile(r"(?:[A-Za-z0-9+/]{4})*(?:[A-Za-z0-9+/]{2}==|[A-Za-z0-9+/]{3}=)?")


class WalletError(PhraseError):
    pass


def _wallet_b64(b):
    return base64.b64encode(b).decode()


def _wallet_unb64(s, nbytes, what):
    if not isinstance(s, str) or not _B64_RE.fullmatch(s):
        raise WalletError(f"this wallet file's {what} is not base64")
    raw = base64.b64decode(s)
    if len(raw) != nbytes:
        raise WalletError(f"this wallet file's {what} is {len(raw)} bytes, where the format has {nbytes}")
    return raw


def _wallet_int(v):
    """JSON gives 1 and 1.0 as different things here and the same thing in the page: read both as the page does."""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return v if isinstance(v, int) and not isinstance(v, bool) else None


def _wallet_address(seed, pq):
    """The name a wallet file carries: the Algorand address, or for a PQ master phrase "pq-" and its seed id
    (the Falcon address needs key generation, which neither this file nor the page runs)."""
    if pq:
        return "pq-" + sha512_256(pq_falcon_seed(seed))[:8].hex()
    return algorand_address(ed25519_public_key(seed))


def _wallet_aad(w):
    k, c = w["kdf"], w["cipher"]
    return "|".join(str(x) for x in (w["format"], w["version"], w["kind"], w["address"], k["name"], k["hash"],
                                     k["iterations"], k["salt"], c["name"], c["nonce"])).encode()


def _wallet_key(password, salt, rounds):
    try:
        pw = unicodedata.normalize("NFKC", password).encode("utf-8")
    except UnicodeEncodeError:
        raise WalletError("the password holds a character that cannot be written as UTF-8")
    return hashlib.pbkdf2_hmac("sha512", pw, salt, rounds, 32)


def wallet_name(w):
    return f"{w['address']}.dmnemonic-wallet.json"


def wallet_seal(seed, pq, password, salt=None, nonce=None, rounds=None):
    """seed: 32 bytes. pq: a Falcon-1024 master phrase, whose file is named by its seed id. Returns the wallet dict.
    salt and nonce are only for test vectors; normal use draws them from the OS CSPRNG."""
    if not isinstance(seed, (bytes, bytearray)) or len(seed) != 32:
        raise WalletError("a wallet file holds one 32-byte key")
    if not isinstance(password, str) or len(password) < WALLET_PASSWORD_MIN:
        raise WalletError(f"the password needs at least {WALLET_PASSWORD_MIN} characters")
    salt = secrets.token_bytes(16) if salt is None else bytes(salt)
    nonce = secrets.token_bytes(12) if nonce is None else bytes(nonce)
    rounds = WALLET_ROUNDS if rounds is None else rounds
    if len(salt) != 16 or len(nonce) != 12:
        raise WalletError("a wallet file has a 16-byte salt and a 12-byte nonce")
    if _wallet_int(rounds) is None or not WALLET_ROUNDS_MIN <= rounds <= WALLET_ROUNDS_MAX:
        raise WalletError(f"rounds must be a whole number from {WALLET_ROUNDS_MIN} to {WALLET_ROUNDS_MAX}")
    w = {"format": WALLET_FORMAT, "version": WALLET_VERSION,
         "kind": "algorand-falcon1024-master" if pq else "algorand-ed25519",
         "address": _wallet_address(bytes(seed), pq),
         "kdf": {"name": "PBKDF2", "hash": "SHA-512", "iterations": int(rounds), "salt": _wallet_b64(salt)},
         "cipher": {"name": "AES-256-GCM", "nonce": _wallet_b64(nonce)}, "sealed": ""}
    w["sealed"] = _wallet_b64(aesgcm_seal(_wallet_key(password, salt, w["kdf"]["iterations"]), nonce, bytes(seed), _wallet_aad(w)))
    return w


def wallet_open(text, password):
    """text: the file's JSON text, or the dict already parsed. Returns (seed, pq, address).
    Raises WalletError on a wrong password, an edited file, or a key that does not give the address the file names."""
    w = text
    if isinstance(text, (str, bytes, bytearray)):
        try:
            w = json.loads(text)
        except (ValueError, RecursionError):
            raise WalletError("this is not a wallet file")
    if not isinstance(w, dict) or w.get("format") != WALLET_FORMAT:
        raise WalletError("this is not a dmnemonic wallet file")
    version = _wallet_int(w.get("version"))
    if version != WALLET_VERSION:
        raise WalletError(f"this wallet file is version {w.get('version')}, which this tool does not read")
    kdf, cipher = w.get("kdf"), w.get("cipher")
    if (not isinstance(kdf, dict) or kdf.get("name") != "PBKDF2" or kdf.get("hash") != "SHA-512"
            or not isinstance(cipher, dict) or cipher.get("name") != "AES-256-GCM"):
        raise WalletError("this wallet file names a seal this tool does not have")
    rounds = _wallet_int(kdf.get("iterations"))
    if rounds is None or not WALLET_ROUNDS_MIN <= rounds <= WALLET_ROUNDS_MAX:
        raise WalletError("this wallet file asks for an unreasonable number of rounds")
    if not isinstance(w.get("kind"), str) or w["kind"] not in WALLET_KINDS:
        raise WalletError("this wallet file holds a kind of key this tool does not know")
    if not isinstance(w.get("address"), str):
        raise WalletError("this wallet file names no address")
    if not isinstance(password, str):
        raise WalletError("the password must be text")
    pq = WALLET_KINDS[w["kind"]]
    salt = _wallet_unb64(kdf.get("salt"), 16, "salt")
    nonce = _wallet_unb64(cipher.get("nonce"), 12, "nonce")
    sealed = _wallet_unb64(w.get("sealed"), 48, "sealed key")
    # the associated data is built from the values as the page reads them (1.0 is 1 there)
    bound = dict(w, version=version, kdf=dict(kdf, iterations=rounds))
    try:
        seed = aesgcm_open(_wallet_key(password, salt, rounds), nonce, sealed, _wallet_aad(bound))
    except ValueError as e:
        if isinstance(e, WalletError):
            raise
        raise WalletError("it does not open: the password is wrong, or the file was changed")
    address = _wallet_address(seed, pq)
    if len(seed) != 32 or address != w["address"]:
        raise WalletError("the key inside does not give the address this file names")
    return seed, pq, address


# ---------------------------------------------------------------------------
# Known-answer self-test (vectors shared with dmnemonic.html and SPEC.md;
# ed25519/Algorand values come from RFC 8032 and algosdk, not from this file)
# ---------------------------------------------------------------------------

# ---------------------------------------------------------------------------
# Brain wallet: the key is worked out from a phrase, every time, and kept nowhere (docs/BRAIN.md)
# ---------------------------------------------------------------------------

BRAIN_N, BRAIN_WORDS = 1 << 17, 8


def brain_text(s):
    """NFKD, A-Z to a-z, runs of space, tab and line ends to one space, ends trimmed: the page does exactly this."""
    s = re.sub("[A-Z]", lambda m: m.group().lower(), unicodedata.normalize("NFKD", s))
    return re.sub("[ \t\r\n]+", " ", s).strip(" ")


def brain_seed(phrase, detail="", n=BRAIN_N):
    text = brain_text(phrase); words = text.split(" ")
    if len(words) < BRAIN_WORDS or len(set(words)) < BRAIN_WORDS - 1:
        raise PhraseError(f"a brain phrase needs at least {BRAIN_WORDS} words, nearly all different; this one is too easy to guess")
    return hashlib.scrypt(text.encode(), salt=b"dmnemonic/brain/v1\0" + brain_text(detail).encode(), n=n, r=8, p=1, maxmem=1 << 28, dklen=32)


def brain_suggest(lex):
    """Words drawn at random from one tongue: 11 or 12 bits each."""
    return " ".join(secrets.SystemRandom().sample(lex.words, BRAIN_WORDS))


VECTORS = {
    "sha512_256_abc": "53048e2681941ef99b2e29b76b4c7dabe4c2d0c634fc6d46e0e2f13107e7af23",
    "accounts": [
        {
            "seed": "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
            "pub": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
            "address": "25NJQAMCWEFLPVKL73J4SZAHHIHOC4XT3KTCGJNPAINGR5YHKENMEF5QTE",
            "dmnemonic": "crisp sheriff solution ten remove object chair enhance future rather biology era myth image swap crash coffee scatter buffalo depart day twist advance about unfair",
            "demonic": "cernunloch aetherfinn thelemator rubedovash azothlir babalonmor dagdahael tuathrin imbasrin goetiapra imbolcquor annwnroth zacarrin sluacor albedoyth cernunquor manannbal umbrazael brigidgoth machator machamor paimoncarn draoifael draoizael vassagogal"
        },
        {
            "seed": "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
            "pub": "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c",
            "address": "HVABPQ7IIOEVVEVXBKTU2G36XSOJQLGPF3CJNDGAZVK7CKXUMYGA6EOE6Y",
            "dmnemonic": "praise case eternal verb combine issue reject senior match element poem rail believe small provide private network hammer edit term panther puppy tag abstract bone",
            "demonic": "tetrafinn morriganxas annwnfinn astarothrin manannlir fomorsul azothkiel umbraloch vorsgvex geisloch aglawyr goetiakiel imbolcdun thelemazael sigilkiel tetraxas iadvex ceothar geisquor rubedozor hekasseth sigilmael rubedobal draoikiel lughcor"
        }
    ],
    "coven": {
        "seed": "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
        "k": 3,
        "n": 5,
        "coeffs": [
            "202122232425262728292a2b2c2d2e2f303132333435363738393a3b3c3d3e3f",
            "404142434445464748494a4b4c4d4e4f505152535455565758595a5b5c5d5e5f"
        ],
        "shards": [
            "dagdanach fiachloch geismor lilitvash albedokiel fomorbal zorgemor dagdator nuadavash awenrin cernunseth dagdapra tuathpra awenpra ceocor albedoroth awenmael morriganbal dubhlir manannfinn fiachvex baelvex astarothcarn draoikiel draoimor thelemacor",
            "dagdaroth babalonvex babalonkiel caoinquor vorsgtor nuadazor tuathpra annwnrin manannlir cernunsul caoincarn tetrahael baelseth paimonkiel fiachthar umbrator imbolcyth ogamvex vassagovex babalonxas nuadasul brigidmael mananntor ourobwyr draoizael belialkiel",
            "dagdazael iadvex lughdrim nemetonpra gohovex paimonloch awenpra annwnfinn annwnfinn fiachsul qliphmael babalonlir lilithael nuadanach dagdathar umbrahael fomorxas sidhevex anamcor tetrawyr mananndun rubedotor badbtor ourobmor draoimor vorsgrin",
            "dagdathar manannneth nigredoquor aglasul nemetonbal hekasdun lumennach qliphloch mananntor athamethar zacarneth samhainzael fiachpra nigredolir iadsul qliphwyr umbrafinn nemetonvex hekaswyr hekasnach vorsgbal azothpra fiachyth albedothar draoimor umbrasul",
            "dagdadun morriganneth nemetonfael iadrin awenxas imbaszael abraxnach qliphdun annwnsul rubedothar beltanloch fiachroth macharoth imbolcbal gohosul qliphmor abraxlir filivex brigidrin sigilmor gohoxas fomorrin dagdayth albedocarn draoizael morriganhael"
        ]
    },
    "quantum": {
        "source": "go-algorand cmd/algokey/pq_test.go TestPQGenerateUsesMnemonicSizedEntropy",
        "scheme": "f1",
        "entropy": "0102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f20",
        "dmnemonic": "dizzy army link gate asthma dragon expect arch pave deal always baby category age post bid actual good minimum script demand shy abstract ability move",
        "demonic": "dubhnach samhainmor zorgemael cailleachroth samhainmael dubhmael awenroth ogamwyr abraxfinn machanach sidhecarn beltangal dagdanach sidhevex tetradun imbolcmael draoivash caoinzael gohogal umbragoth machaneth aethercarn draoikiel draoinach zacarvex",
        "falcon_seed": "ff681836d409831e7a16231bfcf1fca8e0a27b17a2389ff76ce1a7232af4609a",
        "pq_address": "ZEJ4BLG3XWAUUZQGCEDJLYIC6D2NCWHRSX5DJMDPE54PXXR7G3PCQTARXU",
        "salt": 5
    },
    "hellfire": {
        "words": 4096,
        "first": "gehennaash",
        "last": "devnullobsidian",
        "id": "661d30ed9304cad079971e4ed4b5bbe95605894dbe4303b14f4443bc5f71db93",
        "phrases": [
            "marawick hinnomblast marafurnace devnullcomet hawiyahearth hadescenser kumbhiember drujglare patalavapor ammitpitch apepember saqarglow apepwick nirayaincense molechhearth patalamagma barzakhcinder chinvatpitch gehennablast irkallavapor rauravacrackle sheolcrucible azazelroast tamisraember sheolblaze",
            "lazasear ereshfume tapanaflicker agniobsidian nirayasteam duzakhscald atarpitch azazelflare niflhelbrand tophetspark tartarussizzle chinvatpyre molechmagma muspellsizzle duzakhcenser maliklantern diyucrucible kurcrackle niflhelsoot surtrbroil vaitarhaze duatpyre abaddonglow surtrflicker rauravascorch"
        ],
        "shard": {
            "header": 291,
            "payload": "a65c86acccd87549b1894df581f933dd1f149238387726501b56cb626fdb0019",
            "phrase": "abaddonbeacon vaitarcandle irkallaflare drujsear kurlava narakasoot tapanablast yamasoot yomisizzle tamisrainferno patalagleam yomiburn muspellsoot patalabeacon tamisrabroil narakaflicker zabaniyablaze hinnomsizzle sijjinscorch malikhearth devnullsinge gehennabrand nirayasoot seraphflare vaitarhaze malikash"
        },
        "old22": "marawick hinnomblast marafurnace devnullcomet hawiyahearth hadescenser kumbhiember drujglare patalavapor ammitpitch apepember saqarglow apepwick nirayaincense molechhearth patalamagma barzakhcinder chinvatpitch gehennablast irkallavapor rauravacrackle sheolcrucible",
        "old23": "abaddonbeacon vaitarcandle irkallaflare drujsear kurlava narakasoot tapanablast yamasoot yomisizzle tamisrainferno patalagleam yomiburn muspellsoot patalabeacon tamisrabroil narakaflicker zabaniyablaze hinnomsizzle sijjinscorch malikhearth devnullsinge gehennabrand nirayasoot"
    },
    "luv": {
        "words": 2048,
        "first": "shambaluv",
        "last": "preciousfield",
        "id": "425d859608bfa0fe4be68ef0fca66b78f08b6954d3fc0f7625c69c676954942e",
        "phrases": [
            "karibukiss timelessdawn infinitehome givinghaven radiantjewel belovedluv zawadipearl bountywine prosperwine tenderfeast neemabread plentybloom cherishwine orcharddance generouscircle karibubread utajirisong starlitseed rafikigold jamiihome jamiiluv reflectvow shambafield shambaseed gesturespring",
            "kindreddawn pamojabridge plentydawn dropletwine utajirijewel meadowhand radiantwell starlitkiss sonnetriver abundantkiss embracepath tenderwell neemarain infiniteseed devotedwell kindredbridge adoreriver cornucopiaroot abundantbread givingpromise darlingwish devotedcrown givingsong shambawell amanidance"
        ],
        "shard": {
            "header": 291,
            "payload": "a65c86acccd87549b1894df581f933dd1f149238387726501b56cb626fdb0019",
            "phrase": "zawadiseed adoreriver amanilight treasurefeast serenaderiver reflectkiss lavishfeast plentydawn plentydawn ubuntuhand caringcrown belovedjewel preciouspearl mavunoheart zawadiroot starlitpearl meadowbridge upendoriver granarydance kindredpath utajirirain givinghome tumainihome eternalluv shambaluv sonnetwine"
        }
    },
    "aes_256_gcm": {
        "source": "The Galois/Counter Mode of Operation (McGrew and Viega), test cases 13 and 16",
        "case13_tag": "530f8afbc74536b9a963b4f1c4cb738b",
        "case16": {
            "key": "feffe9928665731c6d6a8f9467308308feffe9928665731c6d6a8f9467308308",
            "nonce": "cafebabefacedbaddecaf888",
            "plain": "d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a721c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b39",
            "aad": "feedfacedeadbeeffeedfacedeadbeefabaddad2",
            "sealed": "522dc1f099567d07f47f37a32a84427d643a8cdcbfe5c0c97598a2bd2555d1aa8cb08e48590dbb3da7b08b1056828838c5f61e6393ba7a0abcc9f66276fc6ece0f4e1768cddf8853bb2d551b"
        }
    },
    "brain": {
        "quick": {"phrase": "  Karibuhome abundantriver shambabloom\nbelovedsong ZAWADIPEARL harambeecircle honeybread timelessdawn ", "detail": "Caf\u00e9 1", "n": 1024, "seed": "60804036f0a8db1170843d13bc1f9d871d183fe2f7a7f43ffe571642ef43071e", "address": "FW3C2FPGOHTXMWWRXJ5PWM64YGSL3EJSACVQEZRSTM5LGEFJDC6SKEGOHE"},
        "full": {"phrase": "  Karibuhome abundantriver shambabloom\nbelovedsong ZAWADIPEARL harambeecircle honeybread timelessdawn ", "detail": "Caf\u00e9 1", "n": 131072, "seed": "b5bcffad28016b6f2ac7eeeaf41ad0d1c4c46c8d664d3d4e28c4ebe61440e8c8", "address": "GKRYFOY4TCBSEWCLGYYFA6KDKW37DBH4AMMLFJ2CQRMCQDZBS3ZWRRDWIE"},
    },
    "wallet": {
        "seed": "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
        "password": "dmnemonic test password",
        "salt": "07070707070707070707070707070707",
        "nonce": "090909090909090909090909",
        "rounds": 100000,
        "name": "25NJQAMCWEFLPVKL73J4SZAHHIHOC4XT3KTCGJNPAINGR5YHKENMEF5QTE.dmnemonic-wallet.json",
        "file": {
            "format": "dmnemonic-wallet",
            "version": 1,
            "kind": "algorand-ed25519",
            "address": "25NJQAMCWEFLPVKL73J4SZAHHIHOC4XT3KTCGJNPAINGR5YHKENMEF5QTE",
            "kdf": {
                "name": "PBKDF2",
                "hash": "SHA-512",
                "iterations": 100000,
                "salt": "BwcHBwcHBwcHBwcHBwcHBw=="
            },
            "cipher": {
                "name": "AES-256-GCM",
                "nonce": "CQkJCQkJCQkJCQkJ"
            },
            "sealed": "jl++wNSgffTiGF3VeEW1hN8PnAYvywsxB/YElaR0Faye8xjhCx5FyjzfwZBlWD6J"
        }
    }
}


def self_test():
    fails = []

    def ok(name, cond):
        if not cond:
            fails.append(name)

    try:
        ok("SHA-512/256", sha512_256(b"abc").hex() == VECTORS["sha512_256_abc"])
        for v in VECTORS["accounts"]:
            seed = bytes.fromhex(v["seed"])
            pub = ed25519_public_key(seed)
            ok("Ed25519", pub.hex() == v["pub"])
            ok("address", algorand_address(pub) == v["address"])
            ok("dmnemonic", " ".join(encode(seed, ALGORAND)) == v["dmnemonic"])
            ok("demonic", " ".join(encode(seed, GRIMOIRE)) == v["demonic"])
            ok("decode", decode(v["demonic"])[0] == seed)

        def refuses(fn, *args):
            try:
                fn(*args)
            except PhraseError:
                return True
            return False

        # hellfire: fixed phrases, the same literals the page checks. A change to the 12-bit packing made alike
        # on both sides still fails here, because these were written down, not computed.
        hf = VECTORS["hellfire"]
        ok("hellfire list", len(set(HELLFIRE_WORDS)) == 4096 == hf["words"] and HELLFIRE_WORDS[0] == hf["first"]
           and HELLFIRE_WORDS[-1] == hf["last"] and lexicon_id(HELLFIRE_WORDS) == hf["id"] == HELLFIRE_ID)
        for v, phrase in zip(VECTORS["accounts"], hf["phrases"]):
            seed = bytes.fromhex(v["seed"])
            ok("hellfire", " ".join(encode(seed, HELLFIRE)) == phrase)
            back = decode(phrase)
            ok("hellfire decode", back == (seed, None, HELLFIRE) and back.legacy is False)
        sh, want = decode(hf["shard"]["phrase"]), (bytes.fromhex(hf["shard"]["payload"]), hf["shard"]["header"], HELLFIRE)
        ok("hellfire shard", sh == want and sh.legacy is False and " ".join(encode(sh[0], HELLFIRE, sh[1])) == hf["shard"]["phrase"])
        old = decode(hf["old22"])
        ok("hellfire old 22-word form", old == (bytes.fromhex(VECTORS["accounts"][0]["seed"]), None, HELLFIRE) and old.legacy is True)
        old = decode(hf["old23"])
        ok("hellfire old 23-word shard", old == want and old.legacy is True)
        # luv: fixed phrases and one shard, written down in vectors.json as hellfire's are
        lv = VECTORS["luv"]
        ok("luv list", len(set(LUV_WORDS)) == 2048 == lv["words"] and lexicon_id(LUV_WORDS) == lv["id"] == LUV_ID)
        for v, phrase in zip(VECTORS["accounts"], lv["phrases"]):
            seed = bytes.fromhex(v["seed"])
            ok("luv", " ".join(encode(seed, LUV)) == phrase and decode(phrase) == (seed, None, LUV))
        sh = lv["shard"]
        ok("luv shard", decode(sh["phrase"]) == (bytes.fromhex(sh["payload"]), sh["header"], LUV))
        ok("numbered layout", all(decode(render(encode(want[0], lex), lex))[0] == want[0] for lex in (ALGORAND, GRIMOIRE, HELLFIRE, LUV)))

        c = VECTORS["coven"]
        shards = coven_split(bytes.fromhex(c["seed"]), c["k"], c["n"], [bytes.fromhex(x) for x in c["coeffs"]])
        ok("coven split", [" ".join(encode(y, GRIMOIRE, h)) for h, y in shards] == c["shards"])
        read = lambda t: (lambda dec: (dec[1], dec[0]))(decode(t))
        exact, every = coven_bind([read(t) for t in c["shards"][-c["k"]:]]), coven_bind([read(t) for t in c["shards"]])
        ok("coven bind", exact.hex() == c["seed"] and exact.unconfirmed is True and every.hex() == c["seed"] and every.unconfirmed is False)
        # what a bind must refuse: a shard numbered 0, an unknown version, two different shards with one number,
        # and a surplus shard that is not on the same curve
        s1, s2, s3, s4 = (read(t) for t in c["shards"][:4])
        other = (s3[0], bytes(b ^ 1 for b in s3[1]))
        ok("coven refuses", refuses(coven_bind, [s1, s2, (0x120, s3[1])]) and refuses(coven_bind, [s1, s2, (0x223, s3[1])])
           and refuses(coven_bind, [s1, s2, s3, other]) and refuses(coven_bind, [s1, s2, other, s4])
           and refuses(coven_bind, [s1, s1, s2]) and refuses(coven_bind, []) and refuses(coven_split, bytes(32), 2.9, 3)
           and refuses(decode, " ".join(encode(s3[1], GRIMOIRE, 0x120)))
           and refuses(decode, " ".join(encode(s3[1], HELLFIRE, 3000))))
        q = VECTORS["quantum"]
        entropy = bytes.fromhex(q["entropy"])
        ok("PQ phrase", decode(q["demonic"])[0] == entropy and " ".join(encode(entropy, ALGORAND)) == q["dmnemonic"])
        ok("PQ Falcon seed", pq_falcon_seed(entropy).hex() == q["falcon_seed"])
        if pq_helper():
            ok("PQ address (go-algorand vector)", pq_account(entropy)["address"] == q["pq_address"])
        # AES-256-GCM: test cases 13 and 16 of the GCM specification, then the fixed wallet file the page opens too
        g = VECTORS["aes_256_gcm"]
        ok("AES-256-GCM case 13", aesgcm_seal(bytes(32), bytes(12), b"").hex() == g["case13_tag"])
        gk, gn, gp, ga = (bytes.fromhex(g["case16"][x]) for x in ("key", "nonce", "plain", "aad"))
        sealed = aesgcm_seal(gk, gn, gp, ga)
        ok("AES-256-GCM case 16", sealed.hex() == g["case16"]["sealed"] and aesgcm_open(gk, gn, sealed, ga) == gp)
        ok("AES-256-GCM refuses", refuses(lambda: _reraise(aesgcm_open, gk, gn, sealed[:-1] + bytes([sealed[-1] ^ 1]), ga)))
        wv = VECTORS["wallet"]
        wseed = bytes.fromhex(wv["seed"])
        wfile = wallet_seal(wseed, False, wv["password"], bytes.fromhex(wv["salt"]), bytes.fromhex(wv["nonce"]), wv["rounds"])
        ok("wallet seal", wfile == wv["file"] and wallet_name(wfile) == wv["name"])
        ok("wallet open", wallet_open(json.dumps(wv["file"]), wv["password"]) == (wseed, False, wv["file"]["address"]))
        # one refusal here (the label is bound in); the wrong password and lowered rounds are in tests/, since
        # each try costs a full key derivation and this runs before every command
        ok("wallet refuses", refuses(wallet_open, dict(wv["file"], address="A" + wv["file"]["address"][1:]), wv["password"]))
        bv = VECTORS["brain"]["quick"]
        ok("brain", brain_seed(bv["phrase"], bv["detail"], bv["n"]).hex() == bv["seed"])
        r1, r2 = secrets.token_bytes(64), secrets.token_bytes(64)
        ok("CSPRNG", r1 != r2 and len(set(r1)) > 16)
    except Exception as e:  # any crash is a failure, never a pass
        fails.append(f"exception: {e}")
    return fails


def _reraise(fn, *args):
    """For the self-test: a ValueError from the cipher counts as a refusal."""
    try:
        return fn(*args)
    except ValueError as e:
        raise PhraseError(str(e))


# ---------------------------------------------------------------------------
# Presentation
# ---------------------------------------------------------------------------


def gather_entropy(nbytes, incantation=None):
    raw = secrets.token_bytes(nbytes)
    if not incantation:
        return raw
    # Extra input is hashed *into* the OS randomness; it can never weaken it.
    return hashlib.sha512(raw + b"\x00incantation\x00" + incantation.encode()).digest()[:nbytes]


def describe(payload, pq=False):
    if not pq:
        return {"kind": "Algorand account (ed25519)",
                "address": algorand_address(ed25519_public_key(payload))}
    info = {"kind": "Algorand PQ account (Falcon-1024, scheme f1)",
            "seed id": sha512_256(pq_falcon_seed(payload))[:8].hex()}
    acct = pq_account(payload)
    if acct:
        info["address"] = acct["address"]
        info["salt"] = acct["salt"]
    else:
        info["address"] = "build tools/pqaddr (docs/QUANTUM.md) or run: algokey pq import -m '<dmnemonic phrase>'"
    return info


def render(words, lex, show_gloss=False, numbered=True):
    lines = []
    for i, w in enumerate(words, 1):
        g = GLOSSES[lex.name](lex.lookup(w)) if show_gloss and lex.name in GLOSSES else ""
        lines.append(f"{i:>3}. {w:<{20 if lex in (HELLFIRE, LUV) else 14}}{g}".rstrip() if numbered else w)
    return "\n".join(lines)


PQ_WARNING = ("This is a post-quantum master phrase. Never import it into an ed25519 wallet:\n"
              "that publishes an ed25519 key made from the same 32 bytes, which a quantum attacker\n"
              "could use to sign for that ed25519 account, and it puts the master phrase in software\n"
              "that does not treat it as a post-quantum secret.")

ARGV_WARNING = ("warning: the {what} was given as an argument. It can be read in this machine's process list while\n"
                "the command runs, and the shell has likely written it to its history file. Give it on stdin instead:\n"
                "run the command with no {what} and type or pipe it in.")

LEGACY_NOTE = ("old 22-word form (23 for a shard): it has an 8-bit check only, so a wrong word passes about once\n"
               "in 256. Compare the address with your record, then rewrite the phrase as 25 words (translate).")

UNCONFIRMED_NOTE = ("NOT CONFIRMED: exactly {k} shards were given, the fewest that bind, so nothing here checks that they\n"
                    "come from one split. Shards of two different splits give a key that is no one's, with no error.\n"
                    "Compare the address above with the one written down when the key was split. If it differs, do not\n"
                    "use this key. One more shard of the same coven lets the tool check it itself.")


def _print_identity(payload, pq=False):
    for k, v in describe(payload, pq).items():
        print(f"  {k:<12} {v}")


def _warn(text):
    print(text, file=sys.stderr)


def _hidden(prompt):
    """One line typed at the terminal without being shown. Raises PhraseError when there is no terminal."""
    try:
        return getpass.getpass(prompt)
    except (EOFError, KeyboardInterrupt):
        raise PhraseError("nothing was typed")


def _read_phrase(words, what="phrase"):
    """The phrase from stdin: a hidden prompt on a terminal, the whole input when piped. Arguments still work,
    with a warning, so older scripts keep running."""
    if words and words != ["-"]:
        _warn(ARGV_WARNING.format(what=what))
        return " ".join(words)
    if sys.stdin.isatty():
        text = _hidden(f"{what} (typing is hidden; numbers and commas are ignored): ")
    else:
        text = sys.stdin.read()
    if not text.strip():
        raise PhraseError(f"no {what} given")
    return text


def _read_shards(args):
    """Shards from stdin, one a line: hidden prompts on a terminal (an empty line ends), every line when piped.
    Lines with no words, and the '— shard 1 of 5 —' lines that split prints, are passed over."""
    if args and args != ["-"]:
        _warn(ARGV_WARNING.format(what="shards"))
        return list(args)
    lines = []
    if sys.stdin.isatty():
        while True:
            line = _hidden(f"shard {len(lines) + 1} (typing is hidden; an empty line ends): ")
            if not line.strip():
                break
            lines.append(line)
    else:
        lines = sys.stdin.read().splitlines()
    shards = [l for l in lines if re.search(r"[a-z]", l.lower()) and not l.lstrip().startswith(("—", "#", "⛧"))]
    if not shards:
        raise PhraseError("no shards given")
    return shards


def _read_incantation(value):
    if value != "-":
        if value:
            _warn("note: --incantation was given as an argument, so it is in the process list and the shell history. "
                  "It is only extra input mixed into the OS randomness; use --incantation - to type it unseen.")
        return value
    return _hidden("incantation (typing is hidden): ") if sys.stdin.isatty() else sys.stdin.read()


def cmd_summon(a):
    seed = gather_entropy(32, _read_incantation(a.incantation))
    algo, grim = encode(seed, ALGORAND), encode(seed, GRIMOIRE)
    print("⛧ summoned\n")
    _print_identity(seed, a.quantum)
    if a.quantum:
        print("\n" + PQ_WARNING)
    if a.tongue in ("both", "all", "dmnemonic"):
        print(f"\n— dmnemonic ({len(algo)} words, Algorand-compatible) —\n{render(algo, ALGORAND)}")
    if a.tongue in ("both", "all", "demonic"):
        print(f"\n— demonic ({len(grim)} words, grimoire tongue) —\n{render(grim, GRIMOIRE, a.gloss)}")
    for name in [n for n in ("hellfire", "luv", "corpus") if a.tongue in (n, "all") and n in LEXICONS]:
        w = encode(seed, LEXICONS[name])
        print(f"\n— {name} ({len(w)} words) —\n{render(w, LEXICONS[name], a.gloss)}")
    print("\nWrite these down offline. Anyone holding either phrase holds the key.")


def cmd_reveal(a):
    dec = decode(_read_phrase(a.phrase))
    payload, header, lex = dec
    if header is not None:
        k, x = ((header >> 4) & 15) + 1, header & 15
        print(f"coven shard #{x} (threshold {k}) in the {lex.name} tongue — bind {k} shards to reveal")
        if dec.legacy:
            print(LEGACY_NOTE)
        return
    print(f"valid {lex.name} phrase" + (" (read as a PQ master phrase)" if a.pq else ""))
    _print_identity(payload, a.pq)
    if dec.legacy:
        print(LEGACY_NOTE)
    if not a.pq:
        print("  (if this is a post-quantum master phrase, add --pq)")


def cmd_brain(a):
    if a.suggest:
        print(brain_suggest(LEXICONS[a.suggest]))
        _warn("These words are the key. Learn them, keep one copy on paper, and use them once: dmnemonic.py brain")
        return
    if sys.stdin.isatty():
        phrase = _hidden("brain phrase (typing is hidden): "); detail = _hidden("personal detail, if you used one (Enter for none): ")
    else:
        phrase, _, detail = sys.stdin.read().partition("\n\n")      # a blank line sets the detail apart
    seed = brain_seed(phrase, detail)
    print("brain wallet"); _print_identity(seed)
    if a.show_phrase:
        print("\n" + render(encode(seed, ALGORAND), ALGORAND))
    _warn("Anyone who guesses the phrase owns this account. One wrong letter opens a different, empty one: compare the address.")


def cmd_translate(a):
    dec = decode(_read_phrase(a.phrase))
    payload, header, lex = dec
    if dec.legacy:
        _warn(LEGACY_NOTE)
    target = LEXICONS[a.to] if a.to else (GRIMOIRE if lex is ALGORAND else ALGORAND)
    words = encode(payload, target, header)
    print(" ".join(words) if a.oneline else render(words, target, a.gloss))


def cmd_split(a):
    dec = decode(_read_phrase(a.phrase))
    payload, header, lex = dec
    if header is not None:
        raise PhraseError("that is already a shard")
    if dec.legacy:
        _warn(LEGACY_NOTE)
    target = LEXICONS[a.tongue] if a.tongue else lex
    shards = coven_split(payload, a.threshold, a.shards)
    print(f"⛧ coven of {a.shards}, any {a.threshold} may bind\n")
    _print_identity(payload, a.pq)
    print("  Write this down beside every shard: it is how a later bind is checked.")
    for h, y in shards:
        print(f"\n— shard {h & 15} of {a.shards} —")
        print(" ".join(encode(y, target, h)))


def cmd_bind(a):
    shards, legacy = [], False
    for s in _read_shards(a.shards):
        dec = decode(s)
        payload, header, _ = dec
        if header is None:
            raise PhraseError("not a shard: " + " ".join(s.split()[:3]) + " …")
        legacy = legacy or dec.legacy
        shards.append((header, payload))
    secret = coven_bind(shards)
    print("⛧ bound" + (" — NOT CONFIRMED, read the note below" if secret.unconfirmed else " — the extra shards agree") + "\n")
    _print_identity(secret, a.pq)
    target = LEXICONS[a.tongue]
    print("\n" + render(encode(secret, target), target, a.gloss))
    if secret.unconfirmed:
        print("\n" + UNCONFIRMED_NOTE.format(k=((shards[0][0] >> 4) & 15) + 1))
    if legacy:
        print("\n" + LEGACY_NOTE)


def cmd_wallet_seal(a):
    if a.rounds is not None and not WALLET_ROUNDS_MIN <= a.rounds <= WALLET_ROUNDS_MAX:
        raise WalletError(f"--rounds must be from {WALLET_ROUNDS_MIN} to {WALLET_ROUNDS_MAX}")
    out_dir = a.out or "."
    if not os.path.isdir(out_dir):
        raise WalletError(f"--out must be a folder that exists: {out_dir}")
    dec = decode(_read_phrase([]))
    payload, header, _ = dec
    if header is not None:
        raise PhraseError("that is a coven shard, not a key: bind the coven first")
    if dec.legacy:
        _warn(LEGACY_NOTE)
    address = _wallet_address(payload, a.pq)
    path = os.path.join(out_dir, wallet_name({"address": address}))
    if os.path.lexists(path):
        raise WalletError(f"{path} is already there: it is not written over. Move it away first, or use --out.")
    _warn(f"sealing {address}")
    password = _hidden(f"password for the wallet file (at least {WALLET_PASSWORD_MIN} characters, typing is hidden): ")
    if len(password) < WALLET_PASSWORD_MIN:
        raise WalletError(f"the password needs at least {WALLET_PASSWORD_MIN} characters")
    if _hidden("the same password again: ") != password:
        raise WalletError("the two passwords differ: nothing was written")
    w = wallet_seal(payload, a.pq, password, rounds=a.rounds)
    try:
        # O_EXCL: the file is made new or not at all, readable by its owner only
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise WalletError(f"{path} is already there: it is not written over")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(w, indent=1) + "\n")
    # read it back with the same password before saying it is written
    with open(path, encoding="utf-8") as f:
        if wallet_open(f.read(), password)[0] != payload:
            raise WalletError(f"{path} was written but does not open to the same key: do not rely on it")
    print(f"wrote {path}")
    print(f"  kind         {w['kind']}")
    print(f"  address      {w['address']}")
    print(f"  seal         PBKDF2-HMAC-SHA-512, {w['kdf']['iterations']} rounds, AES-256-GCM")
    print("The file opens only with the password: there is no way to recover a lost one. It is as strong as the\n"
          "password and no stronger. Keep the written phrase as well.")


def cmd_wallet_open(a):
    try:
        if os.path.getsize(a.file) > 65536:
            raise WalletError(f"{a.file} is too large to be a wallet file")
        with open(a.file, encoding="utf-8") as f:
            text = f.read()
    except (OSError, UnicodeDecodeError) as e:
        raise WalletError(f"cannot read {a.file}: {e}")
    seed, pq, address = wallet_open(text, _hidden("password of the wallet file (typing is hidden): "))
    print("opened: the password is right and the key inside gives the address the file names")
    _print_identity(seed, pq)
    if pq:
        print(f"  file name    {address}")
    if a.show_phrase:
        target = LEXICONS[a.tongue]
        print("\n" + (" ".join(encode(seed, target)) if a.oneline else render(encode(seed, target), target)))
        print("\nAnyone who sees these words holds the key. Clear the screen when you are done.")
        if pq:
            print("\n" + PQ_WARNING)
    else:
        print("  (the phrase is not shown; add --show-phrase to print it)")


def cmd_selftest(a):
    fails = self_test()
    if fails:
        print("✗ self-test FAILED: " + ", ".join(fails))
        return 1
    print("✓ self-test passed (SHA-512/256, Ed25519 RFC 8032, Algorand address + mnemonic, grimoire, hellfire and luv fixed phrases,\n"
          "  coven, PQ seed, AES-256-GCM, wallet file, CSPRNG)")
    print("✓ PQ address matches go-algorand's algokey test vector" if pq_helper()
          else "· PQ address check skipped: tools/pqaddr is not built (docs/QUANTUM.md)")
    return 0


def cmd_lexicon(a):
    lex = LEXICONS[a.tongue]
    g = GLOSSES.get(lex.name, lambda i: "")
    if a.id:
        print(lexicon_id(lex.words))
        return
    for i, w in enumerate(lex.words):
        print(f"{i:>4}  {w:<20} {g(i)}".rstrip() if a.gloss else w)


def main(argv=None):
    p = argparse.ArgumentParser(prog="dmnemonic", description=__doc__.split("\n\n")[0].strip())
    p.add_argument("--lexicon", metavar="FILE", help="a wordlist made by tools/hellfire.py from a corpus: the 'corpus' tongue")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("summon", help="forge a new account in both tongues")
    s.add_argument("--quantum", action="store_true", help="Algorand native post-quantum (Falcon-1024) master phrase")
    s.add_argument("--tongue", choices=["both", "all", "dmnemonic", "demonic", "hellfire", "luv", "corpus"], default="both")
    s.add_argument("--incantation", help="extra entropy mixed into the OS randomness; '-' asks for it unseen (or reads stdin)")
    s.add_argument("--gloss", action="store_true", help="show what the words mean")
    s.set_defaults(fn=cmd_summon)

    on_stdin = "leave it out: the phrase is then read from stdin (a hidden prompt on a terminal). As arguments it shows in the process list and the shell history."
    s = sub.add_parser("reveal", help="check a phrase and show its address (phrase on stdin)")
    s.add_argument("phrase", nargs="*", help=on_stdin)
    s.add_argument("--pq", action="store_true", help="treat the phrase as a post-quantum master phrase")
    s.set_defaults(fn=cmd_reveal)

    s = sub.add_parser("brain", help="work out a key from a phrase you remember (on stdin, never as an argument); see docs/BRAIN.md")
    s.add_argument("--suggest", nargs="?", const="luv", choices=["demonic", "hellfire", "luv"], metavar="TONGUE", help="print 8 random words to learn (demonic, hellfire or luv) and stop")
    s.add_argument("--show-phrase", action="store_true", help="also print the 25 wallet words")
    s.set_defaults(fn=cmd_brain)

    s = sub.add_parser("translate", help="convert between the tongues (phrase on stdin)")
    s.add_argument("phrase", nargs="*", help=on_stdin)
    s.add_argument("--to", choices=["dmnemonic", "demonic", "hellfire", "luv", "corpus"])
    s.add_argument("--gloss", action="store_true")
    s.add_argument("--oneline", action="store_true")
    s.set_defaults(fn=cmd_translate)

    s = sub.add_parser("split", help="shard a phrase into a k-of-n coven (phrase on stdin)")
    s.add_argument("phrase", nargs="*", help=on_stdin)
    s.add_argument("-k", "--threshold", type=int, default=3)
    s.add_argument("-n", "--shards", type=int, default=5)
    s.add_argument("--tongue", choices=["dmnemonic", "demonic", "hellfire", "luv", "corpus"])
    s.add_argument("--pq", action="store_true", help="treat the phrase as a post-quantum master phrase")
    s.set_defaults(fn=cmd_split)

    s = sub.add_parser("bind", help="recombine coven shards (on stdin, one shard a line)")
    s.add_argument("shards", nargs="*", help="leave them out: shards are then read from stdin, one a line (hidden prompts on a terminal). "
                   "As arguments (each shard one quoted argument) they show in the process list and the shell history.")
    s.add_argument("--tongue", choices=["dmnemonic", "demonic", "hellfire", "luv", "corpus"], default="dmnemonic")
    s.add_argument("--gloss", action="store_true")
    s.add_argument("--pq", action="store_true", help="treat the phrase as a post-quantum master phrase")
    s.set_defaults(fn=cmd_bind)

    s = sub.add_parser("selftest", help="run the known-answer tests")
    s.set_defaults(fn=cmd_selftest)

    s = sub.add_parser("wallet", help="a key sealed under a password in a file (PBKDF2-HMAC-SHA-512, AES-256-GCM); the page opens the same file")
    wsub = s.add_subparsers(dest="wallet_cmd", required=True)
    w = wsub.add_parser("seal", help="phrase on stdin, password typed twice unseen; writes <address>.dmnemonic-wallet.json and never writes over a file")
    w.add_argument("--out", metavar="DIR", help="the folder to write into (default: the current folder)")
    w.add_argument("--pq", action="store_true", help="the phrase is a post-quantum master phrase")
    w.add_argument("--rounds", type=int, help=f"PBKDF2 rounds (default {WALLET_ROUNDS}, never under {WALLET_ROUNDS_MIN})")
    w.set_defaults(fn=cmd_wallet_seal)
    w = wsub.add_parser("open", help="check the password and print the address; the phrase only with --show-phrase")
    w.add_argument("file")
    w.add_argument("--show-phrase", action="store_true", help="also print the phrase: anyone who sees it holds the key")
    w.add_argument("--tongue", choices=["dmnemonic", "demonic", "hellfire", "luv", "corpus"], default="dmnemonic")
    w.add_argument("--oneline", action="store_true")
    w.set_defaults(fn=cmd_wallet_open)

    s = sub.add_parser("lexicon", help="print a tongue: the grimoire (2048 words), hellfire (4096), luv (2048), or a corpus lexicon")
    s.add_argument("--tongue", choices=["demonic", "hellfire", "luv", "corpus"], default="demonic")
    s.add_argument("--id", action="store_true", help="print only the SHA-256 that names the wordlist")
    s.add_argument("--gloss", action="store_true")
    s.set_defaults(fn=cmd_lexicon)

    a = p.parse_args(argv)
    try:
        if a.lexicon:
            load_lexicon(a.lexicon)
        for k in ("tongue", "to"):
            if getattr(a, k, None) == "corpus" and "corpus" not in LEXICONS:
                raise PhraseError("the corpus tongue needs --lexicon FILE (make one with tools/hellfire.py)")
    except (PhraseError, OSError) as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1
    # No key is made, read, split, bound, sealed or opened unless the known-answer tests pass first.
    if a.cmd not in ("selftest", "lexicon"):
        fails = self_test()
        if fails:
            print("✗ refusing to touch a key: self-test failed: " + ", ".join(fails), file=sys.stderr)
            return 2
    try:
        return a.fn(a) or 0
    except PhraseError as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
