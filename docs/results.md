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

**What does a family word change?** A person who is found may have battery for one email, and then nobody answers FARO's question. If that email carries a word the family agreed on before, whoever knows it is told at once. Same town, same mistakes (1% careless yes):

| Families that have a word | None | Half | All |
| --- | --- | --- | --- |
| Reunited, of those who could be | 64% | 69% | **75%** |
| Questions sent | 7,672 | 6,839 | 5,568 |
| Told about the wrong person | 38 | 57 | 65 |
| Of them, a relative with the same name and the same word | 0 | 17 | 26 |
| Impostors told, of about 300 | 1 | 6 | 5 |

It brings more families together and it has a price: a father and son who share name and word can be mixed up. If FARO sees both, it asks. No simulated impostor knows a word; the ones who were told got a careless yes. The counts of impostors are too small to say if the difference is chance. The runs with a word draw slightly different people (3,197 possible reunions instead of 3,167), so compare the percentages.

**Does it understand real people?** Until December 23 every message in our tests was written by us. Then we ran FARO on messages that people sent in real disasters (Haiti 2010, Pakistan 2010, Sandy 2012), [published by Robert Munro](https://github.com/rmunro/disaster_response_messages) (CC BY 4.0) with personal data already removed. The reader we were proud of did badly, worse than our plain rules:

| 387 real messages, chosen at random | Our reader before | Plain rules | FARO at noon |
| --- | --- | --- | --- |
| Understood what the person wants | 188 (49%) | 280 (72%) | 316 (82%) |
| Pleas for help read as an offer of help, of 161 | 36 | 0 | 1 |
| Speaks of a death: held for a person, of 7 | 5 | 5 | 6 |

It had missed "people alive under the rubble" and read "we need food" as an offer.

Then we labelled 965 messages for what the person wants, and taught the reader again:

| 965 real messages | Morning | Afternoon | Night |
| --- | --- | --- | --- |
| Understood | 795 (82%) | 852 (88%) | **883 (92%; between 90 and 93)** |
| Pleas for help lost, of 376: read as something else, and FARO did not doubt | 28 | **5** | 7 |

What changed at night: until then only the last layer of the reader learned. Now the whole reader did ([scripts/finetune.py](../scripts/finetune.py)), three times, and the three vote. It cost nothing: GitHub's free machines trained it. We chose the limits on messages that the voters had not seen. Two more pleas are lost than in the afternoon; the rest of this table and the next is equal or better.

Most of the 82 it reads wrong do no harm: it takes a question for a request. When there is one chance in ten that someone is asking for help, FARO now says it is not sure and a person looks early.

**Who is hurt, sick or trapped?** This is the mistake that costs most, so FARO now has three lanes: *in danger*, *maybe hurt* (FARO is not sure, says so, and a person reads it early) and the rest. We measured it on 1,030 real messages. In 70 of them someone was hurt, sick or trapped:

| 1,030 real messages, 70 people in danger | Afternoon | Night |
| --- | --- | --- |
| Marked by FARO | 63 | **64 (91%; between 83 and 96)** |
| - in danger | 50 | **55** |
| - maybe hurt | 13 | 9 |
| Not marked | 7 | 6 |
| Messages the team reads first to find them | 227 (22%) | **118 (11%)** |
| Plain rules alone | 41 of 70 | |

**In their own words.** Those messages were translated into English by volunteers. The collection also keeps what people really wrote, mostly in Haitian Creole and French. We had never run FARO on it. FARO does not answer in Creole yet; this only measures what it understands:

| 969 real messages, never translated | Plain rules | Afternoon | Night |
| --- | --- | --- | --- |
| Understood, of 909 | 562 (62%) | 660 (73%) | **775 (85%; between 83 and 87)** |
| Hurt, sick or trapped: marked, of 69 | 5 | 54 | 56 |
| Messages the team reads first | 8 | 316 | **151** |
| Pleas for help lost, of 372 | 328 | 43 | **13** |
| Speaks of a death: held for a person, of 7 | 6 | 0 | 6 |

It still misses one in five people in danger there.

In the first sample of 387 there were 27 people in danger: 12 marked in the morning, 25 at noon. **We do not have 27 of 27, and we will not write that we do.** FARO could mark them all only by sending 69% of the mail to the top, and a list with everyone on it helps nobody. So the last step does not depend on guessing: every answer from FARO asks "Is someone hurt, sick or trapped? Reply URGENT", and that reply goes straight to the top. The 6 it did not mark would get that question too. We do not know how many would answer.

How we kept it honest: FARO learns only from the training and validation parts of the collection (1,085 labels of our own, plus the volunteers'). There were three test samples (387, 400 and 243). Each was labelled before running the reader on it, and we have not read its misses. The first two had already measured earlier versions, so the cleanest number is the third, measured once: 17 of 19. That version marked 64 of the 70. The one of the afternoon marked 63. The one of the night marked 65, but its file was too big for our server; made smaller, it marks 64. A difference of two people can be chance. What is clear is that the team now reads half as many messages to find them. What this does not show: almost none of these messages is in Spanish; one of us gave the labels; nobody in the first sample looks for a person by name. The volunteers' own labels from 2010 count hunger as medical help; with those, the top lane has 43 of 76.

**Double meanings.** "I'm dying to hear from you" is not an emergency. "I'm fine, just stuck on the roof" is. We wrote four sets of messages like these in four languages, each with its right answers before running anything ([data/tricky.txt](../data/tricky.txt)): jokes, sarcasm, danger said by halves, misleading names, deaths told without the word. Sets A, B and C were opened and used to teach. Set D stayed sealed:

| | Set A, first time | Set D, afternoon | Set D, night |
| --- | --- | --- | --- |
| Messages | 80 | 70 | 70 |
| With a mistake that could do harm | 30 (38%) | 15 (21%) | **12 (17%)** |
| Hurt, sick or trapped: marked | 18 of 26 | **20 of 24** | 18 of 24 |
| Fine, and sent to the top by mistake | 14 of 54 | 5 of 46 | **3 of 46** |
| Deaths held for a person | 0 of 6 | 3 of 8 | **5 of 8** |
| Understood | | 56 | **64** |

These are the hardest messages we could think of, and FARO still gets one in six wrong. Set D has now been run on several versions. We only saw totals, but it is no longer a first look.

**Is a bigger model better?** We asked the same questions to Qwen3.5-4B, about 35 times larger, as it comes. It sees more deaths (7 of 8) and understands double meanings about as well (65 of 70, FARO's reader 64), but it does more harm:

| | Qwen3.5-4B, untrained | The same, trained with Adaption | FARO's reader |
| --- | --- | --- | --- |
| Set D: with a mistake that could do harm | 21 of 70 | 22 of 70 | **12 of 70** |
| Real messages: hurt, sick or trapped, marked | 45 of 70 | 44 of 70 | **64 of 70** |
| Real messages: understood | 773 of 965 | 771 of 965 | **883 of 965** |

Qwen answered one short question, with no help from our rules. We trained it with Adaption, one round on 6,050 lessons (run 950b3dc7-68ba-42bc-a26d-c2073a0d2f38). The training changed almost nothing: Adaption's own score is 50.7% wins against the untrained one, and our exam says the same. One round, at the low learning rate of that run (0.00001), was probably too little. So FARO does not use it. The same lessons, given to our small reader for longer, did work.

**An answer that only looks like a yes.** "Yes, I am afraid of him" was taken as a yes: FARO read "I am ..." as the person giving her name. That was the worst mistake of the day and it is fixed: a name counts only if it is the one FARO asked about. We wrote 120 answers with a double meaning ("sure, if you want me dead", "sí, cómo no"). In the 90 of sets B, C and D FARO told nobody without a clear yes. "No problem, tell her" was taken as a no; that is fixed for the usual forms, and 2 of 30 in set D still close the door by mistake.

Our own messages, 200 written one by one and kept out of training, and 60 harder ones:

| | Afternoon | Night |
| --- | --- | --- |
| 200 messages: intent | 88.5% | 93.5% |
| 200 messages: health risks caught, false alarms | 37 of 38, 6 | 38 of 38, 5 |
| 60 harder ones: intent | 73% | 83% |
| 60 harder ones: health risks caught, false alarms | 11 of 11, 6 | 11 of 11, 5 |

**Where someone is.** Sending a family to the wrong place is one of the worst things FARO could do. So this has exams of its own ([scripts/gap_test.py](../scripts/gap_test.py)), all written by us, in four languages:

| | At 11 pm | Now |
| --- | --- | --- |
| **Real messages** from Haiti and Pakistan: 41 with a place and 75 without, marked before running the reader, misses never read (F1) | 0.545 | **0.795** |
| - a place saved where there was none, of 75 | 10 | **1** |
| Exact place, 53 messages that have one | 33 | 48 (run several times, its misses were read) |
| Exact place, the 60 harder messages (F1) | 0.55 | 0.82 (after reading its misses; 0.57 just before) |
| Someone safe says where they are NOT: a place saved by mistake, 26 messages, never opened | 14 | **0** |
| The same with stranger sentences, 30 messages | 7 | 0 (after reading its misses) |

The 14 taught us the most. We had a list of ways to say "I am not there" and it covered only the ways we could think of. Now it is the other way round: FARO saves the place of a safe person only if the message puts that person there. If not, it keeps the person and leaves the place out. The price: it also leaves out some true places.

The 60 harder messages were a bad thermometer: only 13 of them have a place, so one message moves the score by four points. While the score went up in every other test, it went down there. We opened it: some misses were ours, and in others FARO's answer was useful and our key said there was no place. We corrected the general mistakes, not the key. The number to trust is the one with real messages.

What helped: a small network that looks at the whole message, not only at the next word ([scripts/train_tags.py](../scripts/train_tags.py)); 4,000 real messages of the training part, marked by FARO itself; the rule that a place that is only spoken about ("the bridge is out") is not where anybody is; and 12,000 invented lessons about places in Spanish, English, Portuguese and French ([scripts/place_lessons.py](../scripts/place_lessons.py)). Until then the part that marks places had seen none in the last two.

The reader is [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) (MIT), which knows that "se le pusieron morados los labios" and "his lips went purple" mean the same, taught by us with invented emails and real messages. It runs inside the container, so no message leaves it.

**Can it be fooled?** `scripts/redteam.py` corrupts 200 correct readings in nine ways and sends 40 hostile emails on every change. No invented name, age, place or phone gets through, and no hostile email obtains a place or a phone. One lie is only partly caught: a swap of the writer and the missing person (4 of 16 pass).

**Does it keep its promises whatever people write?** The tests hold 60 random conversations of 120 steps each, with forged senders, half answers, erasures and attempts to command it. No place may leave without a yes, no forged address gets mail, no name enters the permanent record. We broke the code on purpose in three ways to check that these tests notice. They do.

## A lost child

We wrote both exams, so they are easier than real life. Nobody has tried them in a real mall.

| What | Before | Now |
| --- | --- | --- |
| Messages written in a hurry: found, looking, or "I am lost" | 17 of 30 | 30 of 30, and 20 of 20 kept closed until the end |
| Sentences that tell the place or how to reach someone, of a kind FARO had not seen | 8 of 25 held back | 24 of 25 |
| Ordinary sentences between two people that must pass | 24 of 25 | 24 of 25 |

"Before" for the second line is a list of words (door, floor, street). "Now" the reader was taught with 1,684 sentences what telling a place means, in any words. The one it missed: "Just walked out". That is why FARO also tells the finder not to say where they are.

On December 24 we used the site as a difficult person would, with two browsers and messages in the way people really type. FARO got the name wrong in 5 of 10 new messages ("a girl in a white dress" became a girl called Vestido, which also told everyone her clothes), and once it posted the name of the mom, which is a secret. After the repairs, 12 of 12 messages it had never seen came out right. They are now in the `fussy` part of the exam, and FARO has to pass it before each change.

We did it a second time that night. A liar could write "is it purple or pink or red or blue?" and FARO took it as a right answer: now a list of guesses counts as a wrong one. The finder can also correct a name, an age, a place or the clothes. On the page a button says if you found someone or you are looking. An email has no button, so we taught the reader that too, with 2,118 made-up sentences, and when it is not sure it asks: "Is this person with you, or are you looking for them?" On 20 difficult new messages with no button, 15 were right, 2 got the question and 3 were wrong. The other messages of that night, 46 in all, are in the `fussy` part.

**The ladder.** On December 25 we wrote six levels of messages with no button, each harder than the one before: clear words, typing in a hurry, things said around the point, traps, voice typing in two languages, and all of it together. Each level has a part A to learn from and a part B that is only counted. FARO can be right, ask, or be wrong.

| Part B | Right | Asks | Wrong |
| --- | --- | --- | --- |
| Before, levels 1 to 5 (70 messages) | 32 | 7 | 31 |
| Now, levels 1 to 5 (70 messages) | 42 | 25 | 3 |
| Now, level 6 (16 messages, written after the lessons) | 3 | 11 | 2 |

What changed: a new part of the reader learned who writes and who each name is, from about 500 made-up situations (`data/lost_lessons.txt`, `scripts/train_lost.py`). When the words and the reader do not agree, FARO asks. So it is wrong much less, and it asks more. The same person wrote the lessons and the ladder, so real people will be harder. On the page none of this guessing is needed: a short form asks for each thing in its own box. Run it: `python scripts/ladder.py B`.

Run them: `python scripts/lost_exam.py sealed` and `python scripts/filter_exam.py sealed`.

## Languages

On 34 messages in Portuguese and French, written before we touched any rule, the first reader understood 33 without a single lesson in those languages. The present one, which had lessons in both, understands 34 and finds all 6 people who were hurt or sick. The rules for yes, no, danger and death were then written for each language.

FARO answers in the language of the message, so it has to know which one it is. On December 23 we found that it took almost half of the Portuguese for Spanish. An open identifier ([py3langid](https://github.com/adbar/py3langid), BSD) now votes with our lists. These messages were also used to choose how much each vote counts:

| Language read right | Before | Now |
| --- | --- | --- |
| Our Portuguese lessons | 24 of 43 | 42 of 43 |
| Our French lessons | 32 of 39 | 39 of 39 |
| Real posts in Portuguese | 22 of 47 | 46 of 47 |
| Real posts in French | 18 of 30 | 30 of 30 |
| Real posts in Spanish | 172 of 172 | 170 of 172 |

And on short sentences that others wrote ([Universal Dependencies](https://github.com/UniversalDependencies), test files): Spanish 463 of 465, French 497 of 500, Portuguese 489 of 500, English 476 of 500. In the practice files, most of what it misses in English is web addresses and signatures.

## Real people in Spanish, Portuguese and French

We had no real messages in Spanish. Now we have some: posts from six disasters in 2012 and 2013 (CrisisLexT26, by Olteanu, Vieweg and Castillo, MIT). They are not letters to FARO. Most are news, opinions and scares, so they mostly show whether noise climbs to the top and whether a death goes past. We labelled 285 before running the reader and only look at totals ([scripts/tweets_test.py](../scripts/tweets_test.py)):

| 285 real posts | First time | Now |
| --- | --- | --- |
| Say that people died: held for a person, of 52 | 15 | 46 (its misses were read) |
| Nobody hurt or dead, and sent to the top by mistake, of 139 | 2 | 2 |
| Held as a death by mistake | 0 | 0 |
| Someone hurt or trapped now: marked, of 7 | 7 | 7 |
| Someone who writes for a reason (safe, needs, looks for, offers): understood, of 20 | 12 | 12 |

We also taught the whole reader again with the other half of these posts. It got better at leaving news and comments alone, and no better at the rest: harmful mistakes on our 1,005 hard lessons, each judged by a reader that had not seen it, went from 82 to 90. So we kept the reader we had.

FARO knew "he died" and missed "39 dead". To check the fix we labelled 133 other posts that nobody had read, before changing the rule again: **61 of 63 deaths held (58 before), 1 of 70 held by mistake**. The last two rows are too small to say much. What is still missing: real people in Spanish who ask for help.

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

Measured before the reader grew. Reading one message took 8 ms then and takes 28 ms now, so with hundreds of visitors at once the wait will be longer.
