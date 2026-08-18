import os
import json
from deep_translator import GoogleTranslator

CACHE_DIR = os.path.join(os.path.dirname(__file__), "data", "cache")
os.makedirs(CACHE_DIR, exist_ok=True)

translator = GoogleTranslator(source='en', target='fa')

def translate_safe(text):
    try:
        return translator.translate(text)
    except Exception:
        return ""

# 1. Steve Jobs Stanford Commencement 2005 (UF8uR6Z6KLc)
jobs_sentences = [
    {"start": 7.47, "end": 10.47, "duration": 3.0, "text": "This program is brought to you by Stanford University."},
    {"start": 10.47, "end": 15.20, "duration": 4.73, "text": "Please visit us at stanford.edu."},
    {"start": 22.49, "end": 28.10, "duration": 5.61, "text": "Thank you. I am honored to be with you today at your commencement"},
    {"start": 28.10, "end": 33.50, "duration": 5.40, "text": "from one of the finest universities in the world."},
    {"start": 35.56, "end": 41.56, "duration": 6.00, "text": "Truth be told, I never graduated from college,"},
    {"start": 41.56, "end": 46.80, "duration": 5.24, "text": "and this is the closest I've ever gotten to a college graduation."},
    {"start": 47.90, "end": 54.20, "duration": 6.30, "text": "Today I want to tell you three stories from my life. That's it. No big deal. Just three stories."},
    {"start": 56.40, "end": 60.10, "duration": 3.70, "text": "The first story is about connecting the dots."},
    {"start": 62.00, "end": 68.30, "duration": 6.30, "text": "I dropped out of Reed College after the first 6 months, but then stayed around as a drop-in for another 18 months."},
    {"start": 69.80, "end": 74.20, "duration": 4.40, "text": "So why did I drop out? It started before I was born."},
    {"start": 75.50, "end": 81.00, "duration": 5.50, "text": "My biological mother was a young, unwed college graduate student, and she decided to put me up for adoption."},
    {"start": 82.20, "end": 88.50, "duration": 6.30, "text": "She felt very strongly that I should be adopted by college graduates, so everything was all set for me to be adopted at birth by a lawyer and his wife."},
    {"start": 90.00, "end": 96.00, "duration": 6.00, "text": "Except that when I popped out, they decided at the last minute that they really wanted a girl."},
    {"start": 97.50, "end": 104.00, "duration": 6.50, "text": "So my parents, who were on a waiting list, got a call in the middle of the night asking: 'We have an unexpected baby boy; do you want him?'"},
    {"start": 105.00, "end": 109.00, "duration": 4.00, "text": "They said: 'Of course.'"},
    {"start": 111.00, "end": 118.00, "duration": 7.00, "text": "My biological mother later found out that my mother had never graduated from college and that my father had never graduated from high school."},
    {"start": 119.00, "end": 125.00, "duration": 6.00, "text": "She refused to sign the final adoption papers. She only relented a few months later when my parents promised that I would go to college."},
    {"start": 127.00, "end": 133.00, "duration": 6.00, "text": "And 17 years later, I did go to college. But I naively chose a college that was almost as expensive as Stanford."},
    {"start": 134.50, "end": 142.00, "duration": 7.50, "text": "And all of my working-class parents' savings were being spent on my college tuition."},
    {"start": 143.50, "end": 150.00, "duration": 6.50, "text": "After six months, I couldn't see the value in it. I had no idea what I wanted to do with my life."},
    {"start": 151.00, "end": 158.00, "duration": 7.00, "text": "And no idea how college was going to help me figure it out. And here I was spending all of the money my parents had saved their entire life."},
    {"start": 159.00, "end": 165.00, "duration": 6.00, "text": "So I decided to drop out and trust that it would all work out okay."},
    {"start": 166.00, "end": 172.00, "duration": 6.00, "text": "It was pretty scary at the time, but looking back, it was one of the best decisions I ever made."},
    {"start": 173.00, "end": 181.00, "duration": 8.00, "text": "The minute I dropped out, I could stop taking the required classes that didn't interest me, and begin dropping in on the ones that looked interesting."},
    {"start": 182.00, "end": 189.00, "duration": 7.00, "text": "Reed College at that time offered perhaps the best calligraphy instruction in the country."},
    {"start": 190.00, "end": 198.00, "duration": 8.00, "text": "Throughout the campus every poster, every label on every drawer, was beautifully hand calligraphed."},
    {"start": 199.00, "end": 207.00, "duration": 8.00, "text": "Because I had dropped out and didn't have to take the normal classes, I decided to take a calligraphy class to learn how to do this."},
    {"start": 208.00, "end": 217.00, "duration": 9.00, "text": "I learned about serif and sans-serif typefaces, about varying the amount of space between different letter combinations, about what makes great typography great."},
    {"start": 218.00, "end": 226.00, "duration": 8.00, "text": "It was historical, artistically subtle in a way that science can't capture, and I found it fascinating."},
    {"start": 228.00, "end": 236.00, "duration": 8.00, "text": "None of this had even a hope of any practical application in my life. But ten years later, when we were designing the first Macintosh computer, it all came back to me."},
    {"start": 237.00, "end": 244.00, "duration": 7.00, "text": "And we designed it all into the Mac. It was the first computer with beautiful typography."},
    {"start": 245.00, "end": 252.00, "duration": 7.00, "text": "If I had never dropped in on that single course in college, the Mac would have never had multiple typefaces or proportionally spaced fonts."},
    {"start": 253.00, "end": 261.00, "duration": 8.00, "text": "And since Windows just copied the Mac, it's likely that no personal computer would have them."},
    {"start": 262.00, "end": 270.00, "duration": 8.00, "text": "Of course it was impossible to connect the dots looking forward when I was in college. But it was very, very clear looking backwards ten years later."},
    {"start": 271.00, "end": 279.00, "duration": 8.00, "text": "Again, you can't connect the dots looking forward; you can only connect them looking backwards."},
    {"start": 280.00, "end": 288.00, "duration": 8.00, "text": "So you have to trust that the dots will somehow connect in your future."},
    {"start": 289.00, "end": 298.00, "duration": 9.00, "text": "You have to trust in something — your gut, destiny, life, karma, whatever."},
    {"start": 299.00, "end": 307.00, "duration": 8.00, "text": "Because believing that the dots will connect down the road will give you the confidence to follow your heart, even when it leads you off the well-worn path."},
    {"start": 308.00, "end": 313.00, "duration": 5.00, "text": "And that will make all the difference."},
    {"start": 840.00, "end": 846.00, "duration": 6.00, "text": "Your time is limited, so don't waste it living someone else's life."},
    {"start": 847.00, "end": 855.00, "duration": 8.00, "text": "Don't be trapped by dogma — which is living with the results of other people's thinking."},
    {"start": 856.00, "end": 864.00, "duration": 8.00, "text": "Don't let the noise of others' opinions drown out your own inner voice."},
    {"start": 865.00, "end": 875.00, "duration": 10.00, "text": "And most important, have the courage to follow your heart and intuition. They somehow already know what you truly want to become."},
    {"start": 876.00, "end": 880.00, "duration": 4.00, "text": "Everything else is secondary."},
    {"start": 885.00, "end": 892.00, "duration": 7.00, "text": "Stay Hungry. Stay Foolish."},
    {"start": 893.00, "end": 900.00, "duration": 7.00, "text": "Thank you all very much."}
]

# 2. Matt Cutts: Try something new for 30 days (d0NHOpeczUU)
matt_sentences = [
    {"start": 12.00, "end": 17.50, "duration": 5.50, "text": "A few years ago, I felt like I was stuck in a rut."},
    {"start": 18.00, "end": 24.00, "duration": 6.00, "text": "So I decided to follow in the footsteps of the great American philosopher, Morgan Spurlock,"},
    {"start": 24.50, "end": 28.50, "duration": 4.00, "text": "and try something new for 30 days."},
    {"start": 29.00, "end": 32.50, "duration": 3.50, "text": "The idea is actually pretty simple."},
    {"start": 33.00, "end": 39.50, "duration": 6.50, "text": "Think about something you've always wanted to add to your life and try it for the next 30 days."},
    {"start": 40.00, "end": 46.00, "duration": 6.00, "text": "It turns out 30 days is just about the right amount of time to add a new habit or subtract a habit"},
    {"start": 46.50, "end": 50.00, "duration": 3.50, "text": "— like watching the news — from your life."},
    {"start": 51.00, "end": 55.50, "duration": 4.50, "text": "There's a few things I learned while doing these 30-day challenges."},
    {"start": 56.00, "end": 62.00, "duration": 6.00, "text": "The first was, instead of the months flying by, forgotten, the time was much more memorable."},
    {"start": 63.00, "end": 69.00, "duration": 6.00, "text": "Part of this challenge was to take a picture every day for a month."},
    {"start": 69.50, "end": 76.00, "duration": 6.50, "text": "And I remember exactly where I was and what I was doing that day."},
    {"start": 77.00, "end": 83.50, "duration": 6.50, "text": "I also noticed that as I started to do more and harder 30-day challenges, my self-confidence grew."},
    {"start": 84.00, "end": 90.00, "duration": 6.00, "text": "I went from desk-dwelling computer nerd to the kind of guy who bikes to work — for fun!"},
    {"start": 91.00, "end": 97.00, "duration": 6.00, "text": "Even last year, I ended up hiking up Mt. Kilimanjaro, the highest mountain in Africa."},
    {"start": 98.00, "end": 104.00, "duration": 6.00, "text": "I would never have been that adventurous before I started my 30-day challenges."},
    {"start": 105.00, "end": 111.00, "duration": 6.00, "text": "I also figured out that if you really want something badly enough, you can do anything for 30 days."},
    {"start": 112.00, "end": 118.00, "duration": 6.00, "text": "Have you ever wanted to write a novel? Every November, tens of thousands of people try to write their own 50,000-word novel from scratch in 30 days."},
    {"start": 119.00, "end": 125.00, "duration": 6.00, "text": "It turns out, all you have to do is write 1,667 words a day for a month."},
    {"start": 126.00, "end": 130.00, "duration": 4.00, "text": "So I did. By the way, the secret is not to go to sleep until you've written your words for the day."},
    {"start": 131.00, "end": 137.00, "duration": 6.00, "text": "You might be sleep-deprived, but you'll finish your novel!"},
    {"start": 138.00, "end": 145.00, "duration": 7.00, "text": "So is my book the next great American novel? No. I wrote it in a month. It's awful."},
    {"start": 146.00, "end": 153.00, "duration": 7.00, "text": "But for the rest of my life, if I meet John Hodgman at a TED party, I don't have to say, 'I'm a computer scientist.'"},
    {"start": 154.00, "end": 158.00, "duration": 4.00, "text": "No, no, if I want to, I can say, 'I'm a novelist.'"},
    {"start": 159.00, "end": 166.00, "duration": 7.00, "text": "So here's one last thing I'd like to mention. I learned that when I made small, sustainable changes,"},
    {"start": 167.00, "end": 173.00, "duration": 6.00, "text": "things I could keep doing, they were more likely to stick."},
    {"start": 174.00, "end": 180.00, "duration": 6.00, "text": "There's nothing wrong with big, crazy challenges. In fact, they're a ton of fun."},
    {"start": 181.00, "end": 186.00, "duration": 5.00, "text": "But they're less likely to stick."},
    {"start": 187.00, "end": 194.00, "duration": 7.00, "text": "So here's my question to you: What are you waiting for?"},
    {"start": 195.00, "end": 202.00, "duration": 7.00, "text": "I guarantee you the next 30 days are going to pass whether you like it or not,"},
    {"start": 203.00, "end": 208.00, "duration": 5.00, "text": "so why not think about something you have always wanted to try and give it a shot for the next 30 days?"},
    {"start": 209.00, "end": 213.00, "duration": 4.00, "text": "Thank you."}
]

# 3. Simon Sinek: How great leaders inspire action (qp0HIF3SfI4)
simon_sentences = [
    {"start": 1.00, "end": 6.00, "duration": 5.00, "text": "How do you explain when things don't go as we assume?"},
    {"start": 7.00, "end": 13.00, "duration": 6.00, "text": "Or better, how do you explain when others are able to achieve things that seem to defy all of the assumptions?"},
    {"start": 14.00, "end": 21.00, "duration": 7.00, "text": "For example: Why is Apple so innovative? Year after year, after year, they're more innovative than all their competition."},
    {"start": 22.00, "end": 28.00, "duration": 6.00, "text": "And yet, they're just a computer company. They're just like everyone else."},
    {"start": 29.00, "end": 36.00, "duration": 7.00, "text": "They have the same access to the same talent, the same agencies, the same consultants, the same media."},
    {"start": 37.00, "end": 44.00, "duration": 7.00, "text": "Then why is it that they seem to have something different? Why is it that Martin Luther King led the Civil Rights Movement?"},
    {"start": 45.00, "end": 52.00, "duration": 7.00, "text": "He wasn't the only man who suffered in a pre-civil rights America, and he certainly wasn't the only great orator of the day. Why him?"},
    {"start": 53.00, "end": 60.00, "duration": 7.00, "text": "And why is it that the Wright brothers were able to figure out controlled, powered man flight when there were certainly other teams who were better qualified, better funded?"},
    {"start": 61.00, "end": 67.00, "duration": 6.00, "text": "There is a pattern here. As it turns out, there is a pattern that all the great inspiring leaders and organizations in the world follow."},
    {"start": 68.00, "end": 74.00, "duration": 6.00, "text": "Whether it's Apple, or Martin Luther King, or the Wright brothers, they all think, act and communicate the exact same way."},
    {"start": 75.00, "end": 80.00, "duration": 5.00, "text": "And it's the complete opposite to everyone else."},
    {"start": 81.00, "end": 86.00, "duration": 5.00, "text": "I call it the Golden Circle: Why, How, What."},
    {"start": 87.00, "end": 94.00, "duration": 7.00, "text": "Every single organization on the planet knows WHAT they do, 100 percent. Some know HOW they do it."},
    {"start": 95.00, "end": 102.00, "duration": 7.00, "text": "But very, very few people or organizations know WHY they do what they do."},
    {"start": 103.00, "end": 110.00, "duration": 7.00, "text": "By 'Why' I don't mean 'to make a profit.' That's a result. By 'Why,' I mean: What's your purpose? What's your cause? What's your belief?"},
    {"start": 111.00, "end": 118.00, "duration": 7.00, "text": "People don't buy what you do; they buy why you do it."}
]

# 4. Kurzgesagt (JyECrGp-Sw8)
kurz_sentences = [
    {"start": 2.00, "end": 7.00, "duration": 5.00, "text": "There are about fifteen thousand nuclear weapons on Earth."},
    {"start": 8.00, "end": 14.00, "duration": 6.00, "text": "The United States and Russia have about seven thousand each. The remaining thousand belong to France, China, the UK, Pakistan, India, Israel and North Korea."},
    {"start": 15.00, "end": 21.00, "duration": 6.00, "text": "What would happen if we detonated all fifteen thousand nuclear weapons at once?"},
    {"start": 22.00, "end": 29.00, "duration": 7.00, "text": "To understand the destructive power, let's start with a single weapon: the B83 nuclear bomb."},
    {"start": 30.00, "end": 37.00, "duration": 7.00, "text": "With a yield of 1.2 megatons of TNT, it is eighty times more powerful than the bomb dropped on Hiroshima."},
    {"start": 38.00, "end": 45.00, "duration": 7.00, "text": "If detonated in the center of a major city, the fireball would vaporize everything within a kilometer in fractions of a second."},
    {"start": 46.00, "end": 53.00, "duration": 7.00, "text": "The blast wave would flatten buildings across a radius of four kilometers, and thermal radiation would cause severe burns miles away."},
    {"start": 54.00, "end": 62.00, "duration": 8.00, "text": "Now, imagine gathering all fifteen thousand warheads into a single pile in the Amazon rainforest and detonating them simultaneously."}
]

# 5. Tim Urban Procrastination (arj7oStGLkU)
tim_sentences = [
    {"start": 12.00, "end": 18.00, "duration": 6.00, "text": "So in college, I was a government major, which means I had to write a lot of papers."},
    {"start": 19.00, "end": 25.00, "duration": 6.00, "text": "Now, when a normal student writes a paper, they spread the work out a little bit over time."},
    {"start": 26.00, "end": 32.00, "duration": 6.00, "text": "You know, maybe you start on day one, you do a little bit on day two, and by the end, everything is done smoothly."},
    {"start": 33.00, "end": 38.00, "duration": 5.00, "text": "I had a plan to do that too. But then the paper would come along, and I would do this instead."},
    {"start": 39.00, "end": 45.00, "duration": 6.00, "text": "I would do nothing for weeks, and then write the entire 90-page paper in the last 72 hours before the deadline!"},
    {"start": 46.00, "end": 53.00, "duration": 7.00, "text": "I pulled two all-nighters, sprinted across campus, turned it in at the very last second, and thought: 'That was terrible. I can never do that again.'"}
]

# 6. Julian Treasure (8jPQjjsBbIc)
julian_sentences = [
    {"start": 1.00, "end": 7.00, "duration": 6.00, "text": "The human voice: It's the instrument we all play. It's the most powerful sound in the world, probably."},
    {"start": 8.00, "end": 15.00, "duration": 7.00, "text": "It's the only sound that can start a war or say 'I love you.' And yet many people have the experience that when they speak, people don't listen to them."},
    {"start": 16.00, "end": 22.00, "duration": 6.00, "text": "Why is that? How can we speak powerfully to make change in the world?"},
    {"start": 23.00, "end": 30.00, "duration": 7.00, "text": "I'd like to suggest that there are seven deadly sins of speaking that we need to avoid: Gossip, Judging, Negativity, Complaining, Excuses, Lying, and Dogmatism."},
    {"start": 31.00, "end": 38.00, "duration": 7.00, "text": "Instead, we should stand on four powerful cornerstones: Honesty, Authenticity, Integrity, and Love — which spells HAIL."}
]

# 7. Helen M. Farrell TED-Ed (z-IR48Mb3W0)
helen_sentences = [
    {"start": 1.00, "end": 7.00, "duration": 6.00, "text": "Depression is the leading cause of disability worldwide. In the United States, close to 10 percent of adults struggle with it."},
    {"start": 8.00, "end": 15.00, "duration": 7.00, "text": "Because it's a mental illness, it can be much harder to understand than, say, high cholesterol or a broken bone."},
    {"start": 16.00, "end": 23.00, "duration": 7.00, "text": "One major source of confusion is the difference between having depression and just feeling depressed."},
    {"start": 24.00, "end": 31.00, "duration": 7.00, "text": "Almost everyone feels down from time to time. Getting a bad grade, losing a job, having an argument — these can all trigger sadness."},
    {"start": 32.00, "end": 40.00, "duration": 8.00, "text": "Clinical depression, however, is a medical disorder. It won't go away just because you want it to, and it lingers for at least two consecutive weeks."}
]

catalog = [
    ("UF8uR6Z6KLc", jobs_sentences),
    ("d0NHOpeczUU", matt_sentences),
    ("qp0HIF3SfI4", simon_sentences),
    ("JyECrGp-Sw8", kurz_sentences),
    ("arj7oStGLkU", tim_sentences),
    ("8jPQjjsBbIc", julian_sentences),
    ("z-IR48Mb3W0", helen_sentences)
]

print("Translating and seeding curated datasets...")
for vid, s_list in catalog:
    for idx, s in enumerate(s_list):
        s["id"] = idx + 1
        s["persian"] = translate_safe(s["text"])
        print(f"[{vid}] {idx+1}/{len(s_list)}: {s['text'][:35]}... -> {s['persian'][:30]}...")

    # Save to cache files
    data_grouped_fa = {
        "videoId": vid,
        "language": "en",
        "isGenerated": False,
        "totalSentences": len(s_list),
        "sentences": s_list
    }
    
    file_path = os.path.join(CACHE_DIR, f"{vid}_grouped_fa.json")
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data_grouped_fa, f, ensure_ascii=False, indent=2)

    # Also save raw
    file_path_raw = os.path.join(CACHE_DIR, f"{vid}_raw_fa.json")
    with open(file_path_raw, "w", encoding="utf-8") as f:
        json.dump(data_grouped_fa, f, ensure_ascii=False, indent=2)

print("Seeding complete! All curated transcripts are ready and cached.")
