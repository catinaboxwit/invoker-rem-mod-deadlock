"""Curated topic pools and exact reply matches; ambiguous changes stay optional."""
import json,re,collections
from pathlib import Path
from runtime_common import ROOT
OUT=ROOT/'tests/voice_topic_test01';inv=json.loads((OUT/'inventory/voices.json').read_text(encoding='utf8'))
sources={Path(r['path']).name.removesuffix('.vsnd_c'):r for r in inv['persona']};rules=[]
def add(pattern,topic,pool,tier='core',reason='Same conversational intent or gameplay topic.'):
 rules.append(dict(pattern=pattern,topic=topic,pool=pool.split(),tier=tier,reason=reason))
add(r'^pain_small_','pain / small hit',' '.join('kidvoker_pain_%02d'%i for i in (3,4,5,6,7,8,9,10,11,12)),reason='Short pain vocalizations replace short hit reactions.')
add(r'^pain_big_','pain / heavy hit','kidvoker_pain_01 kidvoker_pain_02 kidvo_la_pain_01 kidvo_la_pain_02 kidvo_la_pain_03',reason='Pain vocalizations remain pain reactions.')
add(r'^pain_death_','death','kidvoker_death_01 kidvoker_death_02 kidvoker_death_08 kidvoker_death_14 kidvo_la_death_08 kidvo_la_death_11',reason='Death reactions use death dialogue; the original timing budget is retained.')
add(r'^low_health_warning$','low health','kidvoker_death_14',reason='Direct illness/low-health wording match; the source line is originally a death response.')
add(r'^(kill_anyhero_|melee_kill_)','kill / taunt','kidvoker_kill_08 kidvoker_kill_09 kidvoker_kill_11 kidvoker_kill_12 kidvoker_kill_13 kidvoker_kill_20 kidvoker_kill_25_02 kidvo_la_kill_01 kidvo_la_kill_02 kidvo_la_kill_13 kidvo_la_kill_14',reason='Generic kill reactions only; avoids naming a Dota hero or Ancient.')
add(r'^revenge_kill$','revenge','kidvoker_attack_14',reason='A retaliation line about being bothered matches the revenge topic.')
add(r'^end_streak$','ending enemy streak','kidvoker_kill_20 kidvoker_kill_08',reason='A short post-kill taunt fits ending an enemy streak.')
add(r'^killstreak_(start|mid|high)_','kill streak / confidence','kidvoker_kill_01 kidvoker_kill_08 kidvoker_kill_19 kidvoker_kill_23 kidvo_la_kill_11_02 kidvoker_level_01',reason='Success and boastful confidence match streak responses; no numerical streak claims.')
add(r'^pick_up_gold_','money / pickup','kidvo_la_bounty_01 kidvo_la_bounty_02_02 kidvo_la_lasthit_07',reason='Currency/reward lines match the souls pickup topic without naming another game currency.')
add(r'^congrats_','congratulations','kidvoker_yes_02 kidvo_la_win_01 kidvoker_win_01',reason='Brief celebratory agreement; does not claim an entire match has ended.')
add(r'^use_power3_','summon / friendly helper','kidvoker_ability_forgespirit_05 kidvoker_ability_forgespirit_06 kidvoker_ability_forgespirit_09 kidvo_la_ability_forgespirit_06_02 kidvo_la_ability_forgespirit_01',reason='Friend/helper summoning matches Rem; also matches the experimental dragon summon.')
add(r'^ping_affermative_','yes / acknowledgement','kidvoker_yes_01 kidvoker_move_03 kidvoker_move_04',reason='Affirmation remains an affirmation.')
add(r'^ping_negative_','no / refusal','kidvoker_no_01',reason='Negative reply remains negative.')
add(r'^ping_thank_you_','thanks','kidvo_la_thanks_01 kidvoker_thanks_01',reason='Direct thanks-to-thanks replacement.')
add(r'^ping_sorry_','apology','kidvoker_deny_07',reason='Explicit apology to a friend; source context is a Dota deny.')
add(r'^ping_on_way$','on my way','kidvoker_move_16',reason='Direct on-my-way wording match.')
add(r'^ping_going_in(?:_\d+)?$','engage / moving in','kidvoker_attack_16 kidvoker_move_12 kidvoker_attack_17',reason='Brief commitment to engage or move in.')
add(r'^ping_attack_enemy$','attack','kidvo_la_attack_01 kidvoker_attack_01',reason='Direct attack command.')
add(r'^ping_wait$','wait','kidvoker_failure_03',reason='Hang-on request matches wait.')
add(r'^ping_(?:ability\d|item|health_nova|warp_stone|silence|refresher|rupture|stim_pack|glitch|kncokdown|rescue_beam|focus_lens|disarm_hex|slowing_hex|vortex_web)_not_ready(?:_alt)?$','cooldown / not ready','kidvoker_notyet_04 kidvoker_notyet_05 kidvoker_notyet_06 kidvo_la_notyet_04 kidvo_la_notyet_07',reason='Not-ready status remains correct; the spoken ability/item name is less specific.')
add(r'^ping_use_warp_stone$','mobility item / blink','kidvo_la_blink_01 kidvoker_blink_01_02','adaptation','Blink mobility analogy; Invoker names a different mobility item or effect.')
add(r'^use_shadow_weave_','invisibility','kidvo_la_ability_ghostwalk_05 kidvoker_invis_01 kidvo_la_invis_01','core','Invisibility topic; Ghost Walk source says he slips from sight.')
add(r'^use_ice_blast_','ice / freeze','kidvo_la_ability_coldsnap_01 kidvo_la_ability_coldsnap_05','adaptation','Same ice/control theme, but Cold Snap is not the name of the Deadlock item.')
add(r'^use_silencer_','silence','kidvoker_notyet_12 kidvo_la_attack_11','adaptation','Interruption theme; not a literal silence-item announcement.')
# Ability and identity experiments are deliberately not in the core VPK.
add(r'^select_','hero selected / identity','kidvoker_spawn_14 kidvoker_spawn_15_02 kidvoker_spawn_03 kidvoker_intro_07 kidvoker_intro_10 kidvo_la_spawn_06','adaptation','Recasts Rem selection dialogue as an Invoker introduction, rather than matching the original sleep/home topic.')
add(r'^unselect_','rest / leaving selection','kidvoker_respawn_03','adaptation','Five-more-minutes line matches sleep; it originated on respawn and may not fit every unselect context.')
add(r'^use_power1_','hostile cast / repel','kidvoker_attack_04 kidvoker_attack_14 kidvo_la_ability_deafeningblast_06_02 kidvoker_attack_19','adaptation','Hostile/repelling spell adaptation for the book throw; no exact pillow/book projectile line exists.')
add(r'^use_power2_','tag along / ally / rest','kidvoker_ability_forgespirit_06 kidvoker_move_12 kidvoker_respawn_03','adaptation','Friendship, joining or rest analogy; source spell is not Tag Along.')
add(r'^use_power4_','sleep / ultimate cast','kidvoker_ability_invoke_01 kidvoker_ability_invoke_03 kidvo_la_ability_invoke_03','adaptation','Generic spell-cast alternative only. Persona has no enemy-sleep command equivalent, so this is not in core.')
add(r'^upgrade_power[1-4]_','ability upgraded / learning','kidvoker_level_06_02 kidvoker_level_14 kidvoker_ability_invoke_04 kidvoker_ability_invoke_07 kidvo_la_level_08 kidvo_la_level_07','adaptation','Matches the upgrade event, but trades Rem ability-specific pillow/sleep/helper wording for magical learning.')
add(r'^ap_reminder_','ability points / learning','kidvoker_level_14 kidvoker_kill_17','adaptation','Learning/mastery topic; does not explicitly tell the player to spend points.')
add(r'^t[1-4]_shop_reminder_','shop / purchasing','kidvoker_purch_01 kidvo_la_purch_03','adaptation','Shopping topic, but purchase dialogue is not a literal reminder that souls are unspent.')

exact={
 'familiar_ping_with_you':('kidvoker_ability_forgespirit_06','friendship / ally attachment','adaptation','Friendship analogy; a summoned friend is a different subject from an allied hero.'),
 'familiar_select_01':('kidvoker_respawn_03','sleepiness','core','Aw, just five more minutes matches reluctance to be awake.'),
 'familiar_select_09':('kidvoker_intro_14','pillow / orbs','adaptation','Persona actually mentions a pillow fort, but its full clip exceeds this short slot; retained as a candidate only if it fits.'),
 'familiar_parry_01':('kidvoker_notyet_10','leave me alone / defense','core','Direct request to leave it alone.'),
 'familiar_parry_02':('kidvoker_attack_14','retaliation / defense','core','A rebuke for being bothered fits a successful defensive parry.'),
 'familiar_parry_03':('kidvoker_notyet_12','leave me alone / defense','core','Leave-it-alone command matches do-not-touch intent.'),
 'familiar_interrupt_04':('kidvoker_no_02','interruption / refusal','core','Nu-uh becomes an emphatic no.'),
 'familiar_close_call_03':('kidvoker_death_14','close call / feeling unwell','core','Poor physical condition after a narrow escape; the source does not claim he has died.'),
 'familiar_use_power3_03':('kidvoker_ability_forgespirit_06','summon / friendly helper','core','Admiration/affection for the helper.'),
 'familiar_use_power3_04':('kidvoker_ability_forgespirit_05','summon / friendly helper','core','Friendship theme when creating a helper.'),
 'familiar_use_power3_08':('kidvoker_ability_forgespirit_09','summon / friendly helper','core','A friendly battle buddy replaces greeting helpers.'),
 'familiar_use_power3_09':('kidvo_la_ability_forgespirit_01','summon / friendly helper','core','Summons the dragon instead of asking the helper to come.'),
 'familiar_match_start_familiar_astro_convo01_02':('kidvoker_spawn_14','conversation / name','core','Identifies the replacement character as Carl. The other hero still addresses Rem.'),
 'familiar_match_start_familiar_astro_convo01_04':('kidvoker_spawn_14','conversation / name','core','Repeated name reply remains a repeated name reply.'),
 'familiar_match_start_familiar_dynamo_convo01_02':('kidvoker_spawn_14','conversation / name','core','Short character introduction; partner audio is unchanged.'),
 'familiar_match_start_familiar_gigawatt_convo03_02':('kidvoker_spawn_14','conversation / name','core','Short character-name reply; partner audio is unchanged.'),
 'familiar_match_start_familiar_unicorn_convo01_03':('kidvoker_spawn_14','conversation / name','core','Name reply in conversation.'),
 'familiar_match_start_familiar_unicorn_convo01_05':('kidvoker_spawn_14','conversation / name','core','Repeated name reply in conversation.'),
}
# Only interchangeable short responses are changed inside fixed conversations.
for row in inv['rem']:
 stem=Path(row['path']).name.removesuffix('.vsnd_c');text=row['text'].strip().lower()
 if 'match_start' not in stem:continue
 if text in ('no.','no!'):exact[stem]=('kidvoker_no_01','conversation / no','core','Preserves the negative reply and existing scene timing.')
 elif text in ('why?','why'):exact[stem]=('kidvoker_move_24','conversation / why','core','Preserves the same question and existing scene timing.')
 elif text in ('mmhm.','mmhmm','it is.','yeah it is.','yeah!'):exact[stem]=('kidvoker_yes_01','conversation / yes','core','Preserves an affirmative reply and existing scene timing.')
 elif text in ('thank you.','thanks.'):exact[stem]=('kidvoker_thanks_01','conversation / thanks','core','Preserves gratitude and existing scene timing.')
 elif text=='yay!':exact[stem]=('kidvoker_yes_02','conversation / celebration','core','Preserves the positive celebratory response.')

for rule in rules:
 for s in rule['pool']:assert s in sources,s
for stem,(source,*_) in exact.items():assert source in sources,source
usage=collections.Counter();matches=[];unmatched=[]
for row in inv['rem']:
 stem=Path(row['path']).name.removesuffix('.vsnd_c');short=stem.removeprefix('familiar_');rule=next((r for r in rules if re.search(r['pattern'],short)),None)
 if stem in exact:
  source,topic,tier,reason=exact[stem];choice=dict(pool=[source],topic=topic,tier=tier,reason=reason)
 elif rule:choice=rule
 else:
  unmatched.append(dict(row,reason='No curated topic match. Specific hero, location, item, sleep/heal meaning or conversation context is retained.'));continue
 # Fit the existing duration; no speed-up, trimming or pitch changes.
 candidates=[sources[s] for s in choice['pool'] if row['duration'] and sources[s]['duration']<=row['duration']+.001]
 if not candidates:
  unmatched.append(dict(row,reason='Topic candidate exceeds the original slot duration; left unchanged.',candidate_topic=choice['topic']));continue
 selected=min(candidates,key=lambda s:(usage[s['path']],choice['pool'].index(Path(s['path']).name.removesuffix('.vsnd_c'))));usage[selected['path']]+=1
 matches.append(dict(target=row['path'],source=selected['path'],rem_text=row['text'],persona_text=selected['text'],original_duration=row['duration'],replacement_duration=selected['duration'],
  topic=choice['topic'],tier=choice['tier'],reason=choice['reason'],events=row['events'],response_groups=row['response_groups'],original_dialogue_available=bool(row['text'])))
(OUT/'mapping.json').write_text(json.dumps(matches,indent=2,ensure_ascii=False),encoding='utf8')
(OUT/'inventory/unmatched.json').write_text(json.dumps(unmatched,indent=2,ensure_ascii=False),encoding='utf8')
(ROOT/'config/voice_topic_test01_rules.json').write_text(json.dumps({'rules':rules,'exact':exact,'duration_policy':'replacement <= original duration; no audio manipulation'},indent=2),encoding='utf8')
print(json.dumps({'matched':len(matches),'core':sum(r['tier']=='core' for r in matches),'adaptations':sum(r['tier']=='adaptation' for r in matches),'unmatched':len(unmatched),'unique_persona_clips':len(usage),'topics':dict(collections.Counter(r['topic'] for r in matches))},indent=2))
