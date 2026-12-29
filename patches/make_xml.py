import sys, struct
E, OUT = sys.argv[1], sys.argv[2]
data = open(E, 'rb').read()
BASE = 0x400000                      # patch address = ELF vaddr + 0x400000 (eboot base convention)
# program headers of this eboot: file backing for original-byte checks
_phoff, = struct.unpack_from('<Q', data, 0x20)
_phnum, = struct.unpack_from('<H', data, 0x38)
_phs = [struct.unpack_from('<IIQQQQQQ', data, _phoff + i * 56) for i in range(_phnum)]
OWN_LO, OWN_HI = 0x0da24000, 0x0da26b00  # our own zero-filled .bss block (zero-xref region)
def orig(addr, n):
    va = addr - BASE
    for t, fl, off, v, pa, fs, ms, al in _phs:
        if t == 1 and v <= va and va + n <= v + fs:
            return data[off + va - v: off + va - v + n]
    if 0x8ec92cc <= va and va + n <= 0x8ecc000: return bytes(n)   # text padding (not file-backed, zero)
    if 0xa349b50 <= va and va + n <= 0xa34c000: return bytes(n)   # RELRO zero tail
    if OWN_LO <= va and va + n <= OWN_HI: return bytes(n)        # our own .bss block
    raise SystemExit(f'{addr:#x} not file-backed')

# Game patches for PPSA38500/PPSA01547 01.003.001 (ported 2026-12-29 from the 01.002.001 generator).
# Each tuple: (address incl. BASE, original bytes, patched bytes); originals are checked against the eboot.
variants = [
  ('60 FPS', "Criminal's original. Requires 120 HZ screen and 120 HZ forced on in settings menu of PS Patch System.", 'Criminal', [
    (0x0449e2a1, 'c5fa1105373da606', '9090909090909090'),
    (0x0411dda6, 'c5fa11053242de06', '9090909090909090'),
    (0x0af01fe0, '8988083d', '3ec3ae39'),
  ]),
  ('Full refresh (60 Hz: 60 cap, 120 Hz: uncapped)', 'Untested. Flip rate 0 instead of 1: caps at the screen refresh. 60 Hz screen = 60 without forcing 120 Hz; 120 HZ forced = no cap below 120, use with VRR (Apply to Unsupported Games). Enable only one the game patch.', 'Criminal + flip-rate edit', [
    (0x0449e2a1, 'c5fa1105373da606', '9090909090909090'),
    (0x0411dda6, 'c5fa11053242de06', '9090909090909090'),
    (0x0af01fe0, '8988083d', '3ec3ae39'),
    (0x04758240, '89de4531f683ee01410f42f6', 'be000000004531f690909090'),
    (0x08891658, '89de4531f683ee01410f42f6', 'be000000004531f690909090'),
    (0x088970d1, '4489f64531ff83ee01410f42f7', 'be000000004531ff9090909090'),
  ]),
  ('PSSR off (frame generation on backports that keep PSSR)', 'Makes the game use its non-PSSR upscaler, as the 13.00 backport does: the frame generation reads its motion vectors there. Needed on 11.60 backports that leave the PSSR check alone. Can be combined with one FPS patch.', 'ps5-mvfg', [
    (0x092c7540, 'ff2512', '31c0c3'),
  ]),
  ('GPU memory -1 GiB (base PS5 frame generation)', "Base PS5: makes the game's single 6236 MiB GPU memory block 1 GiB smaller, so the frame generation's display buffers and memory fit (a base PS5 has ~76 MiB spare, and the game stops at startup without this). Tested on a base PS5, 11.40: plays normally, frame generation runs at stock resolution. Not needed on a PS5 Pro.", 'ps5-mvfg', [
    (0x01041dd8, '0000c08501000000', '0000c04501000000'),
    (0x01042009, '0000c08501000000', '0000c04501000000'),
    (0x00c06e3b, '0000c08501000000', '0000c04501000000'),
    (0x067b8558, '0000c08501000000', '0000c04501000000'),
    (0x06ac1db2, '0000c08501000000', '0000c04501000000'),
    (0x087f7794, '0000c08501000000', '0000c04501000000'),
    (0x087f7b84, '0000c08501000000', '0000c04501000000'),
    (0x088b84b4, '0000c08501000000', '0000c04501000000'),
    (0x08e6d8cc, '0000c08501000000', '0000c04501000000'),
    (0x08e6df48, '0000c08501000000', '0000c04501000000'),
  ]),
  ('Built-in FPS counter', "The game's own FPS / CPU / GPU counter at the bottom of the screen, with its FPS and CPU fields fixed. Uses 36 bytes at 0x09369480 in the code's free tail: check other patches you combine it with do not use that range.", 'ps5-mvfg', [
    (0x01d4decc, '74', 'eb'),
    (0x055cfe0e, '0f85d5010000', '909090909090'),
    (0x055293b0, '0f85a2000000', '909090909090'),
    (0x092c9480, '000000000000000000000000000000000000000000000000000000000000000000000000', '56488d0558d803028d710483fe05720383ee05488b0cc8482b0cf04889c8488b0cf25ec3'),
    (0x01d4df72, '488d05678d5b09c1e103488b0401488b0c11', 'e809b5570790909090909090909090909090'),
  ]),
  ('Motion blur off (cleaner generated frames)', "Turns the game's motion blur off at both places it is read: the blur smears what frame generation interpolates (fewer smeared edges around the player and cars). Sites from leomars32012-cyber's FPS unlocker, as used by LPZ Framegen (Lilpez). Can be combined with the other patches.", 'leomars32012-cyber / LPZ Framegen', [
    (0x04353ac2, '8a8028050000', '30c090909090'),
    (0x067d20f6, '8a8028050000', '30c090909090'),
  ]),
  ('Locked 40 FPS (120 Hz)', 'Untested. Flip rate 2 with 120 HZ forced: every 3rd vblank = even 40 fps. Enable only one the game patch.', 'Criminal + flip-rate edit', [
    (0x0449e2a1, 'c5fa1105373da606', '9090909090909090'),
    (0x0411dda6, 'c5fa11053242de06', '9090909090909090'),
    (0x0af01fe0, '8988083d', '3ec3ae39'),
    (0x04758240, '89de4531f683ee01410f42f6', 'be020000004531f690909090'),
    (0x08891658, '89de4531f683ee01410f42f6', 'be020000004531f690909090'),
    (0x088970d1, '4489f64531ff83ee01410f42f7', 'be020000004531ff9090909090'),
  ]),
  ('Skip intro logos', 'Skips the logo movie at startup.', 'ZiZc3', [
    (0x0472c793, 'cccccccccccccccccc', 'c7470801000000eb0f'),
    (0x0472c7a0, 'e94be8ffffcccccccccccccccccccccc', '817f04a45f0e057502ebe8e940e8ffff'),
  ]),
  ('Close game fix', 'Fixes the hang and the CE-108255-1 error when you close the game from the PS menu after loading a save.', 'Eizovoid', [
    (0x068885d2, '20', '01'),
  ]),
  ('PSSR off, Pro mode kept (frame generation)', 'PS5 Pro: the non-PSSR upscaler frame generation reads, with everything else the Pro gets (its quality settings, memory) left on - use instead of PSSR off. Experimental.', 'ps5-mvfg', [
    (0x065f4a3a, '800b10', '0f1f00'),
  ]),
  ('Draw distance 75%', 'LOD scale 0.75: less CPU and GPU time, things further away switch to simpler models sooner. Enable only one draw distance patch.', 'HSgod', [
    (0x0411ddfa, 'c5fa1083e80c0000c5fa11053e459909', 'b80000403fc5f96ec089053f45990990'),
  ]),
  ('Draw distance 50%', 'LOD scale 0.50: less CPU and GPU time, visible pop-in. Enable only one draw distance patch.', 'HSgod', [
    (0x0411ddfa, 'c5fa1083e80c0000c5fa11053e459909', 'b80000003fc5f96ec089053f45990990'),
  ]),
  ('Ray-traced sun shadows (PS5 Pro look)', "PS5 Pro: ray-traced shadows from the sun (the Pro preset's, one tier lower) on the base preset - sharper, accurate shadows. Costs GPU time in busy places. Experimental.", 'ps5-vi-vr', [
    (0x032ab661, '448bb134010000', '41be0100000090'),
    (0x032aba66, '83bb3401000000', '4885e40f1f4000'),
    (0x032acaa4, '8bb334010000', 'be0100000090'),
    (0x032acabb, '8bb334010000', 'be0100000090'),
    (0x032ad4e2, '448b8844050000', '41b90100000090'),
  ]),
  ('VR Pro: ray-traced sun shadows, Pro tier', "PS5 Pro, the VR graphics page's RT sun shadows PRO on the PS5 preset: the sun's ray-traced shadows at the Pro preset's tier 2, with its smaller sun shadow map (1536). ~10 ms of GPU time a frame in busy places. Applied by the payload at a VR launch.", 'ps5-vi-vr', [
    (0x032ab661, '448bb134010000', '41be0200000090'),
    (0x032aba66, '83bb3401000000', '4885e40f1f4000'),
    (0x032acaa4, '8bb334010000', 'be0200000090'),
    (0x032acabb, '8bb334010000', 'be0200000090'),
    (0x032ad4e2, '448b8844050000', '41b90200000090'),
    (0x0411e2d8, '8b83640c0000', 'b80000000090'),
  ]),
  ('VR Pro: no ray-traced sun shadows', "PS5 Pro, the VR graphics page's RT sun shadows OFF under the Pro graphics tier: no ray-traced sun shadows, the base preset's sun shadow map (2048). Applied by the payload at a VR launch.", 'ps5-vi-vr', [
    (0x032ab661, '448bb134010000', '41be0000000090'),
    (0x032aba66, '83bb3401000000', '4839e40f1f4000'),
    (0x032acaa4, '8bb334010000', 'be0000000090'),
    (0x032acabb, '8bb334010000', 'be0000000090'),
    (0x032ad4e2, '448b8844050000', '41b90000000090'),
    (0x0411e2d8, '8b83640c0000', 'b80200000090'),
  ]),
  ('VR Pro: BVH quality 3', "PS5 Pro, the VR graphics page's RT detail PRO on the PS5 preset: the ray-tracing geometry at the Pro preset's quality 3. Applied by the payload at a VR launch.", 'ps5-vi-vr', [
    (0x0411e310, '8b83bc0c0000', 'b80300000090'),
  ]),
  ('VR Pro: BVH quality 2', "PS5 Pro, the VR graphics page's RT detail BASE under the Pro graphics tier: the ray-tracing geometry at the base preset's quality 2. Applied by the payload at a VR launch.", 'ps5-vi-vr', [
    (0x0411e310, '8b83bc0c0000', 'b80200000090'),
  ]),
  ('First person (R3 + D-pad right)', 'Press R3 + D-pad Right to switch between first and third person on foot. On by itself with VR.', 'ZiZc3', [
    (0x092c92e0, '000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '8b839800000080bbd8000000010f8473c7bbfb48837d88000f8418babbfb80bbd4000000000f850bbabbfb6683bbda000000000f85fdb9bbfb8b0dc1690b0581e10024000081f9002400000f85e5b9bbfb8b0dad690b0581e10024000081f9002400000f84cdb9bbfb810d91690b050024000085c00f84a8c8bbfb83f8020f85b2b9bbfb48b9000000000200000048898b9800000031c0e99ab9bbfb'),
    (0x04e84d03, '80bbd8000000018b83980000000f84500d0000', 'e9d84544049090909090909090909090909090'),
  ]),
  ('First person FOV (VR 70)', "First person 70 degrees tall on foot (54 as shipped), at least 74.3 in a vehicle, no aim zoom (the VR menu's Aim zoom brings it back); with VR, aiming down the sights at the VR menu's Aim field of view and scopes (under 15 degrees) left as the game has them: the headset shows the game at true size. On by itself with VR.", 'nayr (VI-Patch)', [
    (0x092ca300, '000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '4883ec08e8a7dfaaf74883c408488b05e4c7b5044885c00f849100000083b898000000020f8584000000b809eda53fc5f96ec0c5fa5905c5848704c5fa100dcd848704b8cdcc4c3ec5f96ed0c5f25ccab84fec443fc5f96ed0c5f259cac5e857d2c5f25fcab80000803fc5f96ed0c5f25dcab820869442c5f96ed0c5f259cac5fa5fc1b800008c42c5f96ed0c5fa5fd2c5fa11152ca7b504833d21a7b504007504c5f828c2c5fa110553848704c3c7050ca7b50400000000c30f1f8000000000'),
    (0x092ca3c0, '000000000000000000000000000000000000', '48893d31c7b504554889e54157e9a49bbbfb'),
    (0x092cbc00, '0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '4883ec08e8a7c6aaf74883c408c5fa100da78eb504c5e857d2c5f82fca7626b800007041c5f96ed0c5f82f15d06b87047712c5f82f0dc66b87047608c5fa110dbc6b8704c3e9c3e6ffff'),
    (0x03a1a0fd, 'e8aee135fd', 'e8fe1a8b05'),
    (0x04e83f70, '554889e54157', 'e94b64440490'),
  ]),
  ('Render 1368p', 'Renders at 2432x1368 instead of 1440p: between 1296p and 1440p. Enable only one render resolution patch.', "nayr (ZiZc3 / HSgod's 1080p patch)", [
    (0x065f98e0, 'c4e27918051b099e03c5f8138790000000c3cccccc', 'c787900000002222223fc787940000002222223fc3'),
  ]),
  ('Render 1344p', 'Renders at 2389x1344 instead of 1440p: between 1296p and 1440p. Enable only one render resolution patch.', "nayr (ZiZc3 / HSgod's 1080p patch)", [
    (0x065f98e0, 'c4e27918051b099e03c5f8138790000000c3cccccc', 'c78790000000f5491f3fc78794000000f5491f3fc3'),
  ]),
  ('Render 1296p', 'Renders at 2304x1296 instead of 1440p: GPU headroom (VR: heavy scenes). Enable only one render resolution patch.', "nayr (ZiZc3 / HSgod's 1080p patch)", [
    (0x065f98e0, 'c4e27918051b099e03c5f8138790000000c3cccccc', 'c787900000009a99193fc787940000009a99193fc3'),
  ]),
  ('Render 1116p', "Renders at 1984x1116 instead of 1440p: the base PS5's VR default. At exactly 1080p the game puts its HUD target on the motion vectors' memory while the HUD is up, which breaks up frame generation's generated frames; 1116p does not (upstream, base PS5). Enable only one render resolution patch.", "nayr (upstream b873742's 1116p)", [
    (0x065f98e0, 'c4e27918051b099e03c5f8138790000000c3cccccc', 'c787900000004444043fc787940000004444043fc3'),
  ]),
  ('Render 1080p', 'Renders at 1920x1080 instead of 1440p. Enable only one render resolution patch.', 'ZiZc3, HSgod', [
    (0x065f98e0, 'c4e27918051b099e03c5f8138790000000c3cccccc', 'c787900000000000003fc787940000000000003fc3'),
  ]),
  ('Render 720p', 'Renders at 1280x720 instead of 1440p (softer picture). Enable only one render resolution patch.', 'ZiZc3, HSgod', [
    (0x065f98e0, 'c4e27918051b099e03c5f8138790000000c3cccccc', 'c78790000000abaaaa3ec78794000000abaaaa3ec3'),
  ]),
  ('No vignette', 'Removes the dark corners when driving fast or aiming. On by itself at a VR launch.', 'ZiZc3', [
    (0x00d730cd, '0f84e5040000', '660f1f440000'),
    (0x00d730f4, '0f8463020000', '660f1f440000'),
  ]),
  ('No dark edges', 'Removes the dark shading at the top, bottom and sides of the screen (not the vignette: use both). On by itself at a VR launch.', 'OverkillLabs3', [
    (0x067cd689, 'c5f810054f842e07', 'c5f81005dffc8003'),
    (0x067cd6a4, 'c5fa100550842e07', 'c5fa1005947d8203'),
    (0x067cd6b2, 'c5f8c60545842e074c', 'c5f8c605857d82034c'),
    (0x067cd76e, 'c5fa1005de832e07', 'c5fa1005ca7c8203'),
    (0x067cd77c, 'c5f8c605d3832e074c', 'c5f8c605bb7c82034c'),
  ]),
  ('No depth of field', 'Turns off the depth of field blur, so the background stays sharp. On by itself at a VR launch.', 'ZiZc3', [
    (0x0431b9db, '02', '00'),
  ]),
  ('Fast exposure adaptation', 'Eyes adjust to bright and dark scenes in about 0.2 s instead of about 1.5 s. On by itself at a VR launch.', 'nayr', [
    (0x067cb691, 'c5fa10051ba62e07', 'c5fa100577d26303'),
  ]),
  ('No stealth exposure', 'Crouching no longer changes the exposure (the stealth look: darker by day, brighter at night). On by itself at a VR launch.', 'nayr', [
    (0x00d730dc, '0f888d0f0000', '909090909090'),
  ]),
  ('Prone (double-tap Circle)', 'Stand still and double-tap Circle to lie down (from standing or crouched); double-tap again to get up. On by itself at a VR launch.', 'nayr', [
    (0x092cbe60, '0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '50515256b30131f6488d15413e0b05b9040000000b72304881c2c0050000ffc975f283e6200fb60568acb50440883561acb50485f6743985c075358b058f9e7e0589c12b0d47acb504890541acb50481f9900100007719b3008d88bc020000890d23acb5042d10270000890520acb50484db74228b050eacb5042b05509e7e057e143dbc020000770d5e5a595848c704243e45f600c35e5a595884db74054183ff02c34885e4c3'),
    (0x013a7625, 'b3014183ff020f8470010000', 'e83648f2070f847101000090'),
  ]),
  ('No motion blur (full)', 'Removes motion blur completely (the setting and Motion blur off only lower it). On by itself at a VR launch.', 'ZiZc3', [
    (0x03bcf7ef, 'e83ce0ffff', 'c5f857c090'),
    (0x03bcf932, 'e8f9deffff', 'c5f857c090'),
  ]),
  ('No camera-cut blink', "Taking the phone out (and other first-person camera cuts) no longer plays GTA's black wipe and blur transition: the game's 400 ms post effect for them is never started. On by itself at a VR launch.", 'nayr', [
    (0x015407c0, '554889e54157', 'e93b97d80790'),
    (0x092c9f00, '0000000000000000000000000000000000000000', '81ff455cbbb3740b554889e54157e9b36827f8c3'),
  ]),
  ('Low volumetrics', 'Volumetric fog, clouds and light shafts at their lowest quality: GPU headroom. On by itself at a VR launch.', "nayr (HSgod's low_volumetric)", [
    (0x0411e06c, '8b83a80d0000', '31c090909090'),
    (0x0411e078, '8b83a40d0000', '31c090909090'),
  ]),
  ('No RT shadows', 'No ray-traced shadows from cars, people and lamps, the fast soft-shadow filter: GPU headroom. On by itself at a VR launch.', "nayr (HSgod's low_shadows)", [
    (0x02638f88, '8a884d050000', 'b10090909090'),
    (0x032aba7d, '8a8b3c010000', 'b10090909090'),
    (0x0411e211, '8b8068050000', '31c090909090'),
  ]),
  ('Low BVH', 'The ray-tracing geometry at its lowest quality: less ray-tracing work. On by itself at a VR launch.', "nayr (HSgod's low_bvh)", [
    (0x0411e310, '8b83bc0c0000', '31c090909090'),
  ]),
  ('Shadow maps 1280', 'Sun shadow maps 1280 instead of 2048 / 4096: GPU headroom. On by itself at a VR launch.', 'HSgod', [
    (0x0411e2d8, '8b83640c0000', 'b80100000090'),
  ]),
  ('Reflections half size', 'Reflection map 128 instead of 256: GPU headroom. On by itself at a VR launch.', 'HSgod', [
    (0x0411ddc4, '83bb880c000000', '39c09090909090'),
  ]),
  ('PSSR 35 % (PSSR kept)', 'PS5 Pro with PSSR kept: PSSR renders 1344x756 and upscales to 4K. Applied by the VR resolution PSSR 35 % (with PSSR kept for that launch). Enable only one PSSR scale.', 'NBT, Criminal, HSgod, ZiZc3, EizoVoid, leomars32012-cyber', [
    (0x065f56e5, '4181f870080000751a81f9', 'e91666cd02909090909090'),
    (0x092cbd00, '00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '803dbae640050074108b05a18db50485c0740689059b8db5048b05958db50485c07505b83333b33ec5f96ec0e9f69932fd'),
  ]),
  ('PSSR 40 % (PSSR kept)', 'PS5 Pro with PSSR kept: PSSR renders 1536x864 and upscales to 4K. Applied by the VR resolution PSSR 40 %. Enable only one PSSR scale.', "nayr (upstream #164's PSSR 35 %)", [
    (0x065f56e5, '4181f870080000751a81f9', 'e91666cd02909090909090'),
    (0x092cbd00, '00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '803dbae640050074108b05a18db50485c0740689059b8db5048b05958db50485c07505b8cdcccc3ec5f96ec0e9f69932fd'),
  ]),
  ('PSSR 45 % (PSSR kept)', 'PS5 Pro with PSSR kept: PSSR renders 1728x972 and upscales to 4K. Applied by the VR resolution PSSR 45 %. Enable only one PSSR scale.', "nayr (upstream #164's PSSR 35 %)", [
    (0x065f56e5, '4181f870080000751a81f9', 'e91666cd02909090909090'),
    (0x092cbd00, '00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '803dbae640050074108b05a18db50485c0740689059b8db5048b05958db50485c07505b86666e63ec5f96ec0e9f69932fd'),
  ]),
  ('PSSR 52 % (PSSR kept)', "PS5 Pro with PSSR kept: PSSR renders 1984x1116 (31/60 of 4K) and upscales to 4K. Applied by the VR resolution PSSR 52 %. Not exactly 1080p, as the base PS5's 1116p. Enable only one PSSR scale.", "nayr (upstream #164's PSSR 35 %)", [
    (0x065f56e5, '4181f870080000751a81f9', 'e91666cd02909090909090'),
    (0x092cbd00, '00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '803dbae640050074108b05a18db50485c0740689059b8db5048b05958db50485c07505b84544043fc5f96ec0e9f69932fd'),
  ]),
  ('PSSR 60 % (PSSR kept)', 'PS5 Pro with PSSR kept: PSSR renders 2304x1296 and upscales to 4K. Applied by the VR resolution PSSR 60 % (the EXTREME preset). The most GPU time of the scales: busy places stutter. Enable only one PSSR scale.', "nayr (upstream #164's PSSR 35 %)", [
    (0x065f56e5, '4181f870080000751a81f9', 'e91666cd02909090909090'),
    (0x092cbd00, '00000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000', '803dbae640050074108b05a18db50485c0740689059b8db5048b05958db50485c07505b89a99193fc5f96ec0e9f69932fd'),
  ]),
  ('PSSR jitter 128 phases', "PS5 Pro with PSSR kept: the upscaler's sub-pixel jitter repeats after 128 frames instead of 32, as the larger upscale a kept scale needs. Fewer flickering dots where bright sky shows through foliage. No GPU cost. Applied by the payload wherever PSSR is live, any scale.", 'bsk193 (upstream 0d8af16)', [
    (0x065f5538, '1f', '7f'),
    (0x065f5e1d, '1f', '7f'),
  ]),
  ('PSSR texture bias off', 'PS5 Pro with PSSR kept at a low scale: the texture LOD bias loses its extra -1 (-1.51 instead of -2.51 at 35 %), about what the game uses at its own PSSR size. Less sparkle on alpha-tested foliage; distant textures slightly softer. Applied by the payload at PSSR 35 / 40 %.', 'bsk193 (upstream 0d8af16)', [
    (0x065f4e79, 'c5fa58054f4a9e03', '0f1f840000000000'),
    (0x065f663e, 'c5fa58058a329e03', '0f1f840000000000'),
  ]),
  ('PS5 preset with PSSR', "PS5 Pro with PSSR kept: the base PS5's graphics preset (not the Pro's ray-traced tiers), PSSR stays. Applied with the VR resolutions PSSR 35 / 40 / 45 / 52 / 60 % without the Pro graphics tier.", 'Criminal, Raul (VI-Patch)', [
    (0x0139b98a, '4283060d', 'aa9ac508'),
    (0x01e65733, '99e5590c', '01fd1808'),
    (0x0383d004, 'c76cbc0a', '2f847b06'),
    (0x0411ba9d, '2f822e0a', '9799ed05'),
    (0x040977bb, '10c5360a', '78dcf505'),
    (0x0411bd90, '3c7f2e0a', 'a496ed05'),
    (0x044706a2, '2a36f909', '924db805'),
    (0x047596fd, 'cfa5ca09', '37bd8905'),
    (0x0485195d, '6f23bb09', 'd73a7a05'),
    (0x048530a0, '2c0cbb09', '94237a05'),
    (0x06700fd0, 'fb2cd007', '63448f03'),
    (0x07271037, '942c1907', 'fc43d802'),
    (0x087a09b3, '1833c605', '804a8501'),
    (0x087a09d0, 'fb32c605', '634a8501'),
    (0x087a0a90, '3b32c605', 'a3498501'),
    (0x087a0aad, '1e32c605', '86498501'),
    (0x087a2435, '9618c605', 'fe2f8501'),
    (0x087a2452, '7918c605', 'e12f8501'),
    (0x087a2516, 'b517c605', '1d2f8501'),
    (0x087a2533, '9817c605', '002f8501'),
    (0x0889182b, 'a024b705', '083c7601'),
    (0x08edb778, '54855205', 'bc9c1101'),
  ]),
  ('Heat haze switch (VR menu)', "The VR menu's Heat haze row (VR patches page), live: AUTO turns the game's heat-wave distortion off from the first live PSSR switch until the next launch (a switch can leave it drawn over everything far away); OFF and ON at once. On its own it changes nothing. Applied by itself at a VR launch.", 'nayr', [
    (0x065b6eb0, 'c5fa104f64', 'e90b4fd102'),
    (0x092cbdc0, '00000000000000000000000000000000000000000000', '803de58cb50400750ac5fa104f64e9e2b02efd31c0c3'),
  ]),
  ('Script tick (Fly like Superman)', "Lets the mod run its per-frame code on the game's script threads (through the PLAYER_PED_ID native), which the in-game menu's Fly like Superman needs. On its own it changes nothing. Applied by itself at every launch.", 'nayr', [
    (0x06f98eb0, '554889e54157', 'e94b2f330290'),
    (0x092cbe00, '000000000000000000000000000000000000000000000000000000000000000000000000000000', '534889fbe813000000488b05908cb5044885c074054889dfffd05bc3554889e54157e98fd0ccfd'),
  ]),
]


ok = True
for name, note, author, lines in variants:
    for addr, o, n in lines:
        got = orig(addr, len(o) // 2).hex()
        # a backport's eboot (the only plain ELF most people have) already carries the PSSR stub: for that one patch,
        # the site holding the new bytes counts as a match
        if name.startswith("PSSR off (") and got == n:
            print(f"note: {name} {addr:#x} already holds {n} (a backport eboot)"); continue
        if got != o or len(o) != len(n): ok = False; print(f"MISMATCH {name} {addr:#x}: eboot {got} expected {o} new {n}")
print("all original bytes match this eboot" if ok else "NOT WRITING")
if not ok: sys.exit(1)
x = ['<?xml version="1.0" encoding="utf-8"?>', '<Patch>', '  <TitleID>', '    <ID>PPSA01547</ID>', '    <ID>PPSA29660</ID>', '    <ID>PPSA38500</ID>', '  </TitleID>']
for name, note, author, lines in variants:
    x.append(f'  <Metadata Title="the game" Name="{name}" Note="{note}" Author="{author}" PatchVer="1.0" AppVer="01.003.001" AppElf="eboot.bin">')
    x.append('    <PatchList>')
    for addr, o, n in lines: x.append(f'      <Line Type="bytes" Address="{addr:#010x}" Value="{n}" />')
    x += ['    </PatchList>', '  </Metadata>']
x.append('</Patch>')
open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(x) + '\n')
print("wrote", OUT)

# optional 3rd argument: the same patches as a C table for the one payload, which applies the ones switched on
# (/data/vivr/ps5-fg-patch-<id>, the in-game menu's "Game patches" page) at launch - no PS Patch System needed
if len(sys.argv) > 3:
    ids = {"60 FPS": "fps-unlock", "Full refresh": "fps-full", "PSSR off (": "pssr-off", "GPU memory": "gpumem",
           "Built-in FPS": "fpscounter", "Motion blur off": "noblur", "Locked 40": "fps-40",
           "Skip intro": "skipintro", "Close game fix": "closefix", "PSSR off, Pro": "pro-mode",
           "Draw distance 75": "lod-75", "Draw distance 50": "lod-50", "Ray-traced sun": "rt-sun",
           "VR Pro: ray": "rt-sun-pro", "VR Pro: no ray": "rt-sun-off", "VR Pro: BVH quality 3": "bvh-pro",
           "VR Pro: BVH quality 2": "bvh-base",
           "First person (": "fp-toggle", "First person FOV": "fp-fov-vr",
           "Render 1368": "res-1368", "Render 1344": "res-1344",
           "Render 1296": "res-1296", "Render 1116": "res-1116", "Render 1080": "res-1080", "Render 720": "res-720",
           "No vignette": "vignette-off", "No dark edges": "darkedges-off", "No depth of field": "dof-off",
           "Fast exposure": "exposure-fast", "No stealth exposure": "stealth-expo-off", "Prone": "prone", "No motion blur (full)": "noblur-full",
           "No camera-cut blink": "blink-off",
           "Low volumetrics": "vol-low", "No RT shadows": "rtshadows-off", "Low BVH": "bvh-low",
           "Shadow maps 1280": "shadows-1280", "Reflections half": "reflections-half",
           "PSSR 35 %": "pssr-35", "PSSR 40 %": "pssr-40", "PSSR 45 %": "pssr-45", "PSSR 52 %": "pssr-52", "PSSR 60 %": "pssr-60",
           "PSSR jitter 128": "pssr-jitter", "PSSR texture bias": "pssr-lodbias",
           "PS5 preset with PSSR": "ps5-preset", "Heat haze switch": "haze-live", "Script tick": "script-tick"}
    def pid_of(name):
        return next(v for k, v in ids.items() if name.startswith(k))
    def carr(h):
        return ", ".join(f"0x{h[i:i + 2]}" for i in range(0, len(h), 2))
    h = ["/* generated by patches/make_xml.py - do not edit. The game patches of patches/PPSA38500.xml (app 01.003.001),",
         " * each site with the original bytes it must hold before it is written: the one payload applies the ones",
         " * switched on (/data/vivr/ps5-fg-patch-<id>) at launch, with the game stopped (native/one/patches.inc). */",
         "#pragma once", "#include <stdint.h>",
         "struct gp_line { uint32_t addr; uint32_t len; const uint8_t *orig, *patch; }; /* addr: eboot base 0x400000 */",
         "struct gp_patch { const char *id, *name; uint32_t nlines; const struct gp_line *lines; };"]
    for pi, (name, note, author, lines) in enumerate(variants):
        for li, (addr, o, n) in enumerate(lines):
            h.append(f"static const uint8_t gp_o{pi}_{li}[] = {{{carr(o)}}};")
            h.append(f"static const uint8_t gp_n{pi}_{li}[] = {{{carr(n)}}};")
        h.append(f"static const struct gp_line gp_l{pi}[] = {{")
        for li, (addr, o, n) in enumerate(lines):
            h.append(f"    {{{addr:#010x}, {len(o) // 2}, gp_o{pi}_{li}, gp_n{pi}_{li}}},")
        h.append("};")
    h.append("static const struct gp_patch GP_PATCHES[] = {")
    for pi, (name, note, author, lines) in enumerate(variants):
        h.append(f'    {{"{pid_of(name)}", "{name}", {len(lines)}, gp_l{pi}}},')
    h += ["};", f"#define GP_COUNT {len(variants)}"]
    open(sys.argv[3], 'w', encoding='utf-8', newline='\n').write('\n'.join(h) + '\n')
    print("wrote", sys.argv[3])


