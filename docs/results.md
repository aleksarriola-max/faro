# What we measured

Everything here can be run again with the scripts in this repository. All people are made up.

**Does it tell the wrong family?** We simulate a town where we know who is who, with namesakes, spelling slips, missing ages, shelter lists and impostors. Three runs of 3,000 people:

| Assumption | Families told | Without a yes | About the wrong person | Reunited, of those who could be |
| --- | --- | --- | --- | --- |
| People answer correctly | 2,302 | 0 | 0 | 66% |
| 1% say yes to a stranger by mistake | 2,251 | 0 | 38 (1.7%) | 64% |
| Same, and 15% of names or ages are read wrong | 1,937 | 0 | 45 (2.3%) | 55% |

**What does that buy over a public list?** The same simulated town, searched by first name and surname in a shared list, the way people do it today. The list gets every detail FARO got.

| 9,000 simulated people | Public list | FARO |
| --- | --- | --- |
| Families who reach the right person, of 3,167 | 1,657 (52%) | **2,016 (64%)** |
| Families pointed to a stranger | 894 | **38** |
| Impostors who learn where someone is, of 301 | 120 | **1** |

When it happens, the family can answer "not them" and the search reopens. Most missed reunions come from a detail nobody gave or a question nobody answered. These are simulated decisions, not field results.

**Does it understand people?** 200 synthetic messages in Spanish and English, written one by one and kept out of training:

| Reader | Intent accuracy | Health risks caught |
| --- | --- | --- |
| Rules only | 43.5% | 19 of 38 |
| Fallback reader (a classifier and a tagger, 620 KB) | 82.0% | 32 of 38 |
| **FARO's reader** (open multilingual model with our own heads, no GPU, 7 ms) | **87.5%** | **36 of 38** |
| Adaption model | pending | pending |

The same team wrote the messages, the rules and the training phrases, so this is a yardstick and not a promise. So we also wrote 60 harder messages before improving the reader, and we look only at the totals, never at the errors:

| Blind test, 60 messages | Before | Now |
| --- | --- | --- |
| Intent | 57% | 75% |
| Health risks caught | 6 of 11 | 11 of 11 |
| False health alarms | 4 | 8 |
| Names, places (F1) | 0.77, 0.27 | 0.82, 0.42 |

It raises more false alarms because a missed emergency costs more than a wasted minute. Places are its weak side (0.75 on the 200 messages, after we fixed the rules by looking at its mistakes there), which is what the Adaption model is for. While improving the reader we caught ourselves writing training lines that echoed the blind test: we threw that run away, and `data/build.py` now refuses lines that resemble any test message. The same authors wrote both sets, so real messages will be harder still. The 200-message errors are listed in [this folder](.).

The reader is [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT), which knows that "se le pusieron morados los labios" and "his lips went purple" mean the same, plus small heads we train on our synthetic messages. It runs inside the container, so no message leaves it.

**Can it be fooled?** `scripts/redteam.py` corrupts 200 correct readings in nine ways and sends 40 hostile emails on every change. No invented name, age, place or phone gets through, and no hostile email obtains a place or a phone. Two lies are only partly caught: a hidden emergency (2 of 38 pass) and a swap of the writer and the missing person (4 of 16).

**Does it keep its promises whatever people write?** The tests hold 60 random conversations of 120 steps each, with forged senders, half answers, erasures and attempts to command it. No place may leave without a yes, no forged address gets mail, no name enters the permanent record. We broke the code on purpose in three ways to check that these tests notice. They do.

## Languages

The reader never saw a training message in Portuguese or French. On 34 messages written before we touched any rule, it understood 33 and found all 6 people who were hurt or sick. The rules for yes, no, danger and death were then written for each language.

## Deaths and yeses

| Written before we changed the rule | Old rule | Now |
| --- | --- | --- |
| 38 answers that are not a plain yes, taken as a yes | 14 | 0 |
| 24 ways to say that someone died, missed | 17 | 0 |

The same authors wrote these lists and the rules, so real emails will be harder.

## Bad signal

On a slow phone line (400 kbit/s) the first page can be read in about 2 seconds, and FARO's question arrives about 3 seconds after sending. On 60 kbit/s it takes about 10 and 14 seconds. If the signal drops, the page tries again by itself.

## Many visitors at once

On a two-core machine, visitors who all play the whole scene in the same second:

| Visitors | All finished | Usual wait per step |
| --- | --- | --- |
| 20 | 20 | 0.2 s |
| 100 | 100 | 1 s |
| 300 | 300 | 3.6 s |
