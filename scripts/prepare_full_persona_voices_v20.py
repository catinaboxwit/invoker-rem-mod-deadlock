"""Cover the entire Rem voice bank with Persona audio, including broad fallbacks."""
import collections,csv,json,re
from pathlib import Path
from runtime_common import ROOT
OUT=ROOT/'tests/voice_full_test20';OUT.mkdir(parents=True,exist_ok=True)
inventory=json.loads((ROOT/'tests/voice_topic_test01/inventory/voices.json').read_text(encoding='utf8'))
sources={Path(r['path']).name.removesuffix('.vsnd_c'):r for r in inventory['persona']}
prior={r['target']:r for r in json.loads((ROOT/'tests/voice_topic_test01/mapping.json').read_text(encoding='utf8')) if r['tier']=='core'}
pools={}
def pool(name,stems):pools[name]=stems.split()
pool('neutral','kidvo_la_happy_01 kidvo_la_happy_02 kidvo_la_happy_04 kidvo_la_happy_05 kidvo_la_happy_06 kidvo_la_happy_07 kidvoker_move_18 kidvoker_move_24 kidvoker_move_10')
pool('effort','kidvoker_anger_01 kidvoker_anger_04 kidvoker_anger_06 kidvoker_anger_08 kidvoker_anger_08_02 kidvoker_anger_10 kidvo_la_anger_03 kidvo_la_anger_04 kidvo_la_anger_06 kidvo_la_anger_07')
pool('pain',' '.join('kidvoker_pain_%02d'%i for i in range(1,13)))
pool('death','kidvoker_death_01 kidvoker_death_02 kidvoker_death_08 kidvoker_death_14 kidvo_la_death_08 kidvo_la_death_11')
pool('intro','kidvoker_spawn_14 kidvoker_spawn_15_02 kidvo_la_spawn_01 kidvo_la_spawn_02 kidvoker_spawn_03 kidvoker_spawn_04 kidvoker_intro_07 kidvoker_intro_10')
pool('idle','kidvoker_intro_09_02 kidvoker_intro_11 kidvoker_intro_16 kidvoker_intro_17 kidvoker_intro_18 kidvoker_spawn_13 kidvo_la_rare_01 kidvo_la_rare_02 kidvoker_rare_01_02 kidvoker_wheel_all_09 kidvoker_wheel_all_11 kidvo_la_move_25 kidvoker_move_11 kidvoker_ally_19 kidvoker_intro_04 kidvoker_intro_20')
pool('rest','kidvoker_respawn_03 kidvoker_rival_26 kidvo_la_happy_01 kidvo_la_happy_02 kidvo_la_happy_04 kidvo_la_happy_06')
pool('cast','kidvoker_ability_invoke_01 kidvoker_ability_invoke_03 kidvoker_ability_invoke_03_02 kidvoker_ability_invoke_06 kidvoker_ability_invoke_08 kidvoker_ability_invoke_09 kidvoker_ability_invoke_10 kidvoker_ability_invoke_11 kidvoker_ability_invoke_13 kidvoker_ability_invoke_14 kidvoker_ability_invoke_18 kidvo_la_ability_invoke_01 kidvo_la_ability_invoke_02 kidvo_la_ability_invoke_03 kidvo_la_ability_invoke_07')
pool('repel','kidvoker_rival_04 kidvoker_rival_08 kidvoker_attack_14 kidvoker_attack_19 kidvoker_attack_04 kidvo_la_ability_deafeningblast_01 kidvo_la_ability_deafeningblast_06_02')
pool('summon','kidvoker_ability_forgespirit_01 kidvoker_ability_forgespirit_03 kidvoker_ability_forgespirit_05 kidvoker_ability_forgespirit_06 kidvoker_ability_forgespirit_07 kidvoker_ability_forgespirit_08 kidvoker_ability_forgespirit_09 kidvo_la_ability_forgespirit_01 kidvo_la_ability_forgespirit_06_02')
pool('join','kidvoker_move_12 kidvoker_move_16 kidvoker_move_05 kidvoker_ability_forgespirit_06 kidvoker_ability_ghostwalk_01 kidvoker_ally_49')
pool('ultimate','kidvoker_ability_invoke_03 kidvoker_ability_invoke_11 kidvoker_ability_invoke_13 kidvoker_ability_invoke_18 kidvoker_ability_coldsnap_01 kidvo_la_ability_deafeningblast_06_02 kidvoker_intro_04')
pool('learning','kidvoker_level_01 kidvoker_level_02 kidvoker_level_03 kidvoker_level_05 kidvoker_level_06_02 kidvoker_level_07 kidvoker_level_09 kidvoker_level_10 kidvoker_level_11 kidvoker_level_12 kidvoker_level_14 kidvoker_ability_invoke_04 kidvoker_ability_invoke_07 kidvoker_ability_invoke_12 kidvo_la_level_07 kidvo_la_level_08 kidvo_la_level_09')
pool('kill','kidvoker_kill_01 kidvoker_kill_02 kidvoker_kill_04 kidvoker_kill_06 kidvoker_kill_07 kidvoker_kill_08 kidvoker_kill_09 kidvoker_kill_11 kidvoker_kill_12 kidvoker_kill_13 kidvoker_kill_14 kidvoker_kill_17 kidvoker_kill_18 kidvoker_kill_19 kidvoker_kill_20 kidvoker_kill_20_02 kidvoker_kill_21 kidvoker_kill_22 kidvoker_kill_23 kidvoker_kill_25_02 kidvo_la_kill_01 kidvo_la_kill_02 kidvo_la_kill_03 kidvo_la_kill_04 kidvo_la_kill_05 kidvo_la_kill_06 kidvo_la_kill_08 kidvo_la_kill_10 kidvo_la_kill_11_02 kidvo_la_kill_13 kidvo_la_kill_14 kidvo_la_kill_15 kidvoker_rival_67 kidvoker_rival_106 kidvoker_rival_117 kidvoker_rival_123')
pool('success','kidvoker_yes_02 kidvoker_win_01 kidvoker_kill_11 kidvoker_level_06_02 kidvoker_level_11 kidvoker_kill_01 kidvoker_kill_19 kidvoker_ability_invoke_17 kidvo_la_win_01 kidvo_la_level_11 kidvo_la_laugh_12')
pool('money','kidvo_la_bounty_01 kidvo_la_bounty_01_02 kidvo_la_bounty_02_02 kidvo_la_lasthit_06_02 kidvo_la_lasthit_07 kidvoker_purch_02 kidvoker_rival_91')
pool('shop','kidvoker_purch_01 kidvoker_purch_02 kidvoker_purch_03 kidvo_la_purch_03 kidvoker_bottle_01')
pool('failed','kidvoker_failure_01 kidvoker_failure_02 kidvoker_failure_03 kidvoker_failure_04 kidvoker_failure_06 kidvoker_failure_09 kidvoker_failure_11 kidvoker_failure_12 kidvoker_failure_13 kidvo_la_failure_04 kidvo_la_failure_06 kidvo_la_failure_09 kidvo_la_failure_10 kidvo_la_failure_11 kidvo_la_failure_13')
pool('danger','kidvoker_ally_12_02 kidvoker_rival_01 kidvoker_underattack_01 kidvoker_underattack_02 kidvoker_underattack_03 kidvoker_no_02 kidvoker_level_03')
pool('health','kidvoker_death_14 kidvoker_underattack_01 kidvoker_underattack_03')
pool('heal','kidvoker_regen_01 kidvo_la_regen_01 kidvoker_level_11 kidvoker_rival_119 kidvoker_bottle_01')
pool('defense','kidvoker_notyet_10 kidvoker_notyet_11 kidvoker_notyet_12 kidvoker_rival_04 kidvoker_rival_08 kidvoker_ability_icewall_06 kidvoker_no_02')
pool('ice','kidvoker_ability_coldsnap_01 kidvo_la_ability_coldsnap_01 kidvoker_ability_icewall_01 kidvoker_ability_icewall_05 kidvoker_ability_icewall_06')
pool('invis','kidvo_la_ability_ghostwalk_05 kidvoker_ability_ghostwalk_01 kidvoker_ability_ghostwalk_06_04 kidvoker_ability_ghostwalk_06_06 kidvoker_ability_ghostwalk_07_03 kidvoker_invis_01 kidvoker_invis_02')
pool('haste','kidvoker_haste_01 kidvoker_ability_alacrity_02 kidvoker_ability_alacrity_05 kidvoker_ability_alacrity_07 kidvoker_ability_alacrity_08')
pool('power','kidvoker_level_03 kidvoker_level_05 kidvoker_level_11 kidvoker_item_63 kidvoker_item_63_02 kidvoker_attack_09 kidvoker_attack_18')
pool('ready','kidvoker_intro_07 kidvoker_attack_13 kidvoker_attack_16 kidvoker_move_14 kidvoker_ability_invoke_17')
pool('cooldown','kidvoker_notyet_01 kidvoker_notyet_02 kidvoker_notyet_03 kidvoker_notyet_04 kidvoker_notyet_05 kidvoker_notyet_06 kidvoker_notyet_07 kidvoker_notyet_08 kidvoker_notyet_09 kidvo_la_notyet_01 kidvo_la_notyet_04 kidvo_la_notyet_07')
pool('attack','kidvoker_attack_01 kidvoker_attack_05 kidvoker_attack_05_02 kidvoker_attack_06 kidvoker_attack_07 kidvoker_attack_09 kidvoker_attack_10 kidvoker_attack_12 kidvoker_attack_13 kidvoker_attack_16 kidvoker_attack_17 kidvo_la_attack_01 kidvo_la_attack_09')
pool('move','kidvoker_move_07 kidvoker_move_12 kidvoker_move_15 kidvoker_move_16 kidvoker_move_17 kidvoker_move_19 kidvo_la_move_03 kidvo_la_move_05 kidvo_la_move_06 kidvo_la_move_07 kidvo_la_move_09 kidvo_la_move_13 kidvo_la_move_21')
pool('ack','kidvoker_yes_01 kidvoker_yes_02 kidvoker_move_01 kidvoker_move_02 kidvoker_move_03 kidvoker_move_04 kidvoker_move_05 kidvoker_move_13 kidvoker_move_15 kidvoker_move_21 kidvo_la_move_12 kidvo_la_move_14 kidvo_la_move_16')
pool('negative','kidvoker_no_01 kidvoker_no_02 kidvoker_no_03 kidvo_la_failure_13')
pool('thanks','kidvoker_thanks_01 kidvoker_thanks_02 kidvo_la_thanks_01 kidvo_la_thanks_02 kidvo_la_thanks_03 kidvo_la_thanks_04')
pool('sorry','kidvoker_deny_07 kidvoker_kill_21 kidvoker_failure_04 kidvo_la_failure_13')
pool('question','kidvoker_move_24 kidvoker_move_23 kidvoker_failure_02 kidvoker_ally_55 kidvoker_ability_invoke_06 kidvoker_wheel_all_11 kidvoker_ally_06 kidvoker_ally_17 kidvoker_ally_57')
pool('friendly','kidvoker_ally_34 kidvoker_ally_45 kidvoker_ally_46 kidvoker_ally_55 kidvoker_ability_forgespirit_05 kidvoker_ability_forgespirit_06 kidvoker_wheel_all_10 kidvoker_ally_19 kidvoker_ally_26')
for stems in pools.values():
 for stem in stems:assert stem in sources,stem

def choose(row,name,topic,reason,broad=True):return name,topic,reason,broad
def category(r):
 s=Path(r['path']).name.removesuffix('.vsnd_c').removeprefix('familiar_');s=s.removeprefix('asleep_');text=r['text'].lower()
 if s.startswith('effort_'):return choose(r,'effort','physical effort','Nonverbal Persona effort replaces Rem movement/melee grunts.',False)
 if s.startswith('pain_death'):return choose(r,'death','death','Persona death reaction.',False)
 if s.startswith('pain_'):return choose(r,'pain','damage','Persona pain reaction.',False)
 if s.startswith('select_'):return choose(r,'intro','selection','Persona identity introduction replaces every selection variant.')
 if s.startswith('unselect_'):return choose(r,'rest','unselect / rest','Persona sleepy/neutral reaction; no Rem yawn/snore fallback.')
 if 'match_start_' in s:
  if text.strip() in ('no.','no!'):return choose(r,'negative','conversation / refusal','Same reply intent.',False)
  if text.strip() in ('yes.','yeah!','it is.','yeah it is.','mmhm.','mmhmm'):return choose(r,'ack','conversation / agreement','Same reply intent.',False)
  if 'thank' in text:return choose(r,'thanks','conversation / gratitude','Same reply intent.',False)
  if re.search(r"(?:i'm|name's) rem|^rem$",text):return choose(r,'intro','conversation / identity','Persona identity reply.')
  if any(w in text for w in ('sleep','nap','dream','bed')):return choose(r,'rest','conversation / sleep','Nearest Persona sleep/neutral response; exchange may lose its original story.')
  if any(w in text for w in ('pet','friends','buddy','brother')):return choose(r,'friendly','conversation / friendship','Nearest available friendship response.')
  if any(w in text for w in ('school','college','professor','smart','question','triangle','magic','god')):return choose(r,'question','conversation / knowledge','Persona curiosity/magic response; not a verbatim continuation.')
  return choose(r,'question' if '?' in text else 'idle','conversation / adapted chatter','Persona-only response; preserves scene schedule but not the complete original exchange.')
 if s.startswith(('kill_','melee_kill','kill_anyhereo','end_streak','revenge_kill')):return choose(r,'kill','kill / taunt','Persona kill taunt; hero-specific lore/names become generic.')
 if s.startswith(('killstreak','congrats')):return choose(r,'success','streak / success','Persona celebration or confidence.',False)
 if s.startswith('ally_') and 'killed' in s:return choose(r,'failed','ally death','Disappointed reaction replaces named ally-death callout.')
 if s.startswith(('upgrade_power','ap_reminder')):return choose(r,'learning','ability improvement','Persona learning/mastery replaces Rem ability-upgrade wording.')
 if s.startswith(('desperation_power1','use_power1')):return choose(r,'repel','ability 1 / repel','Repelling combat/cast line for the carried-book ability.')
 if s.startswith(('desperation_power2','use_power2')):return choose(r,'join','ability 2 / tag along','Joining, friendship or movement response for attaching to an ally.')
 if s.startswith(('desperation_power3','use_power3')):return choose(r,'summon','ability 3 / helper','Persona forged-spirit/friend summoning matches the dragon helper.',False)
 if s.startswith(('desperation_power4','use_power4')):return choose(r,'ultimate','ability 4 / ultimate','Persona spell/incantation response; no equivalent enemy-sleep command exists.')
 if s.startswith('sleepy_use_power'):return choose(r,'cast','attached / allied ability','Persona casting response replaces sleepy hero-specific chatter.')
 if s.startswith('bespoke_ability'):return choose(r,'join','ability / ally joining','Persona joining/friendship response replaces Rem-specific attachment chatter.')
 if s.startswith('use_'):
  if any(x in s for x in ['ice_blast']):name='ice'
  elif 'shadow_weave' in s:name='invis'
  elif 'vampiric' in s:name='haste'
  elif 'tech_purge' in s:name='heal'
  elif any(x in s for x in ['metal_skin','unstoppable','colossus']):name='power'
  elif 'phantom' in s:name='move'
  elif 'silenc' in s:name='defense'
  else:name='cast'
  return choose(r,name,'item / '+name,'Nearest Persona effect theme; Deadlock item name is omitted.')
 if s.startswith('ping_'):
  p=s[5:]
  if 'not_ready' in p or 'almost_ready' in p:return choose(r,'cooldown','ping / cooldown','Generic timing status; specific item/name and exact almost-ready detail are omitted.')
  if p.startswith(('use_','ult_ready_','heal_ready')):return choose(r,'ready','ping / ready','Persona readiness response; specific hero/item name is omitted.')
  if p.startswith(('affermative',)):return choose(r,'ack','ping / yes','Affirmative reply.',False)
  if p.startswith(('negative','nevermind','ignore_','no_teamfight')):return choose(r,'negative','ping / refusal','Negative/leave-it-alone reply.')
  if p.startswith('thank'):return choose(r,'thanks','ping / thanks','Gratitude reply.',False)
  if p.startswith('welcome'):return choose(r,'ack','ping / welcome','No-problem acknowledgement.')
  if p.startswith('sorry'):return choose(r,'sorry','ping / apology','Persona apology.',False)
  if p.startswith('wait'):return choose(r,'cooldown','ping / wait','Wait/not-yet response.')
  if p.startswith(('good_game','good_job')):return choose(r,'success','ping / congratulations','Positive celebratory reply.')
  if p.startswith(('need_heal',)):return choose(r,'health','ping / needs healing','Poor-health response; explicit healing request is less specific.')
  if p.startswith('can_heal'):return choose(r,'heal','ping / healing','Healing/regeneration theme; named ally is omitted.')
  if p.startswith(('careful_','danger','watch_out','behind_us','over_extend','avatar_under_attack')):return choose(r,'danger','ping / warning','Generic danger reaction; named/location detail is omitted.')
  if p.startswith(('retreat','leaving','be_back','stop_urn')):return choose(r,'defense','ping / disengage','Leave-it-alone/defensive response; no precise tactical/location claim.')
  if p.startswith(('on_way','with_','meet_','request_follow','stay_together')):return choose(r,'join','ping / follow','Joining/friendship response; named ally is omitted.')
  if p.startswith(('attack_','push_','gank','going_in','flank','clear_troopers','take_mid')):return choose(r,'attack','ping / attack','Generic attack command; hero/lane/objective name is omitted.')
  if p.startswith(('defend_','going_to_defend','protect_urn','need_cover')):return choose(r,'defense','ping / defense','Defensive response; hero/lane/objective name is omitted.')
  if p.startswith(('need_help','blue_help','green_help','yellow_help')):return choose(r,'danger','ping / help','Generic danger/under-attack reaction; lane is omitted.')
  if p.startswith(('headed_','heading_','lets_go_','going_','split_push','farm','rat_strat')):return choose(r,'move','ping / movement','Movement response; destination is omitted.')
  if p.startswith(('item_purchase','other_buys','item_suggestion')):return choose(r,'shop','ping / items','Generic item/purchase response; named item is omitted.')
  if p.startswith('pre_game'):return choose(r,'idle','pregame / idle','Persona-only introduction or chatter.')
  if p.startswith(('missing_','check_on_')) or '_missing' in p or 'almost_respawn' in p:return choose(r,'question','ping / inquiry','Generic inquiry instead of named hero/location status.')
  if p.endswith('_dead'):return choose(r,'kill','ping / dead target','Generic death/kill acknowledgement; target name is omitted.')
  if p.endswith('_low_health'):return choose(r,'attack','ping / vulnerable target','Attack cue; explicit health/name information is omitted.')
  if p.startswith(('see_','look_here')) or p.endswith(('_above','_below')):return choose(r,'ready','ping / spotted','Attention/readiness cue; explicit identity/elevation is omitted.')
  return choose(r,'ack','ping / generic acknowledgement','No equivalent Persona tactical callout; uses a generic acknowledgement rather than Rem.')
 if s.startswith(('pick_up_gold','see_money')):return choose(r,'money','currency / rewards','Persona reward theme; currency-specific wording omitted.')
 if s.startswith('see_enemy_metal_skin'):return choose(r,'cooldown','enemy invulnerability / hold fire','Wait/not-yet cue replaces the named invulnerability warning.')
 if '_shop_reminder_' in s:return choose(r,'shop','shop','Persona purchase response replaces shop reminder.')
 if s.startswith(('low_health','close_call')):return choose(r,'health','health / escape','Poor-health reaction.')
 if s.startswith(('outnumbered','be_careful','last_one_standing','enemy_gets_rejuv')):return choose(r,'danger','danger / disadvantage','Generic danger reaction; exact numbers/objective information omitted.')
 if s.startswith(('parry','interrupt')):return choose(r,'defense','defense / interruption','Defensive or refusal response.')
 if s.startswith(('near_miss',)):return choose(r,'failed','near miss','Failure/disappointment reaction.')
 if s.startswith('hunt_'):return choose(r,'attack','hunting','Combat/challenge response.')
 if s.startswith(('leave_base','leaving_area')):return choose(r,'move','moving / leaving','Movement response.')
 if s.startswith(('pick_up_rejuv','tower_got_denied')):return choose(r,'success','objective / success','Success reaction; exact objective name omitted.')
 return choose(r,'idle','miscellaneous / idle fallback','Persona-only neutral chatter replaces an unmatched Rem line.')

usage=collections.Counter();rows=[]
for r in inventory['rem']:
 name,topic,reason,broad=category(r)
 # Keep previously curated core pairs where the new full-coverage selection
 # policy does not require a different pool. Includes exact conversation replies.
 old=prior.get(r['path'])
 if old and not Path(r['path']).name.startswith('familiar_select_'):
  selected=next(v for v in sources.values() if v['path']==old['source']);reason=old['reason'];broad=False;topic=old['topic'];fallback=False
 else:
  eligible=[sources[s] for s in pools[name] if sources[s]['duration']<=r['duration']+.001]
  fallback=not eligible
  if fallback:
   eligible=[sources[s] for s in pools['neutral'] if sources[s]['duration']<=r['duration']+.001]
   reason+=' Requested topic clips exceed this short slot; a nonverbal Persona acknowledgement is used.';broad=True
  assert eligible,(r['path'],r['duration'])
  selected=min(eligible,key=lambda v:(usage[(topic,v['path'])],-len(set(re.findall(r'[a-z]+',r['text'].lower()))&set(re.findall(r'[a-z]+',v['text'].lower()))),-v['duration']))
 usage[(topic,selected['path'])]+=1
 rows.append({'target':r['path'],'source':selected['path'],'rem_text':r['text'],'persona_text':selected['text'],'topic':topic,'reason':reason,'broader_adaptation':broad,
  'short_slot_nonverbal_fallback':fallback,'original_duration':r['duration'],'replacement_duration':selected['duration'],'events':r['events'],'response_groups':r['response_groups']})
assert len(rows)==1938 and len({r['target'] for r in rows})==1938
(OUT/'mapping.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
with (OUT/'mapping.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
 for r in rows:w.writerow(dict(r,events='; '.join(r['events']),response_groups='; '.join(r['response_groups'])))
(ROOT/'config/v20_voice_pools.json').write_text(json.dumps(pools,indent=2))
print(json.dumps({'rem_voice_replacements':len(rows),'unique_persona_samples':len({r['source'] for r in rows}),'short_slot_nonverbal_fallbacks':sum(r['short_slot_nonverbal_fallback'] for r in rows),'broad_adaptations':sum(r['broader_adaptation'] for r in rows),'misc_fallbacks':[r['target'] for r in rows if r['topic']=='miscellaneous / idle fallback']},indent=2))
