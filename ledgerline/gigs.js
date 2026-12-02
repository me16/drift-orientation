/* Ledgerline gigs for the player page (ledgerline/index.html). Players see everything in this file,
   so keep GM secrets out: what happens on each gig goes in gm/jobs.js (same id), shown on the GM page under Tonight → Gigs.
   Other GM notes live on the wiki pages `ledgerline` and `net-settlement`. Use backticks around text so quotes are safe.

   TICKER    lines for the scrolling port strip, `LABEL · text`. Keep secrets out.
   PROFILE   who is browsing. stars and earnings are computed from gigs marked done.
             goals: the Wallet's savings milestones. extra: cr the crew has saved outside Ledgerline
             (sold loot, Marra's jobs), added to the Wallet balance so the milestones show real progress.
   GIGS      one object per listing:
     id       `LL-2207`, also the link: ledgerline/#LL-2207
     title    listing title                 cat      Escort | Retrieval | Security | Labor | Courier | Search | Clinical | Civic
     client   who posted it                 cr, crn  client's star rating and number of reviews (crn 0 = no reviews yet)
     pay      posted pay in cr              fee      Ledgerline's cut, default 0.2 (0 = waived by client)
     bonus    optional extra pay [cr, `condition`]
     where    place on Tamsin               when     timing or duration
     posted   `2h ago`                      expires  `in 3 days`
     min      stars needed (0 = anyone; 4.5 = locked until the crew's rating reaches it)
     status   `open` (default) | `taken` (someone else got it) | `closed` | `done` (the crew did it)
     rating   for `done`: the star rating the crew got (1 to 5). Feeds the profile's stars and earnings.
     bonusPaid for `done`: true if they earned the bonus, so it counts toward earnings.
     blurb    one line on the card          notes    [`...`] the client's listing text
     flags    [`...`] Ledgerline's automated notices on the listing
     featured true pins it to the top as "Matched to your profile"
     own      optional owner-operator rate [cr, `what changes`]: what the gig pays a crew that brings its own hull.
              The app shows it beside the posted pay. Pay it by marking the gig's "own hull" outcome on the GM page.
   To mark a gig the crew finished: status: `done`, rating: 5. To let one vanish: status: `closed`.
*/
window.LEDGERLINE = {

profile: {
  device: `K. VARGAS · Tier 3`,
  holder: `Registered holder's worker profile suspended pending status review.`,
  name: `Guest worker`,
  extra: 8000,                 // savings from outside Ledgerline, in cr. S2: Marra's nav core deal, 4,000 each for Rusty and V'an
  goals: [                     // Wallet milestones, in cr: what a hull costs at Tamsin
    [1000,  `Lease deposit`],
    [3000,  `Hull Finance down payment`],
    [9000,  `Nasty Nancy, outright`],
    [10000, `Trash Heap, outright`],
    [16000, `Used hull, clean title`]],
  unlock: 4.5,                 // stars needed for Premium gigs
  minRated: 3                  // rated gigs before a star rating shows
},

ticker: [                      // the scrolling port strip under the app bar. `LABEL · text`
  `TRAFFIC · Docking queue 14 hulls · Low Dock berths 2 free`,
  `DRIVE ADVISORY · Spool lockout in Ring 2 until 18:00 GST`,
  `COUNCIL OF CAPTAINS · Sits in 3 days · Petitions close tomorrow`,
  `EXCHANGE · 1 cr = 0.88 Corinthian tithe-marks · Copperline scrip suspended`,
  `MED-PROL · Live vitals coverage for guest workers from 40 cr a week`,
  `MARROW · Skim season storm index 7 of 10`,
  `TREATY ZONE · The Lantern is closed to landing. Approach logs are retained.`,
  `IMPOUND · Auction this cycle: 3 light haulers, 1 dropship, sold as is`,
  `ORBITAL OBITUARY · The Requiem Table sits Council week's opening night · Tether lifts every 40 minutes from the Spindle crown`,
  `HULLS · Nasty Nancy 9,000 · Trash Heap 10,000 · Owner-operators earn more on Ledgerline`],

gigs: [

/* ---------------- matched to your profile ---------------- */
{ id: `LL-2271`, featured: true, cat: `Retrieval`,
  title: `Recover four heirlooms from a guest suite. One evening.`,
  client: `Verified client (identity withheld)`, cr: 5.0, crn: 0,
  pay: 8000, fee: 0, bonus: [2000, `if all four pieces arrive in their case, unopened`],
  where: `The Orbital Obituary, above the Spindle`, when: `Council week's opening night, from 20:00 GST · one window of about 5 hours`,
  posted: `11 min ago`, expires: `in 47 hours`, min: 0,
  blurb: `A guest is holding property that isn't his. He'll be at the card table all night. Bring it home.`,
  notes: [
    `Four pieces in one travelling case: a lamp, a vial, a string of beads, and a small bone set in silver. The case is the size of a hymnal and heavier than it looks.`,
    `The current holder is a guest of the Orbital Obituary. He takes his seat at the Requiem Table at 20:00 and doesn't leave it until he has won or lost.`,
    `The case stays in his penthouse suite, at the top of the hotel. So does his household. They are armed, and devout.`,
    `On-station work only. No vessels. Nobody harmed who doesn't insist. The Obituary is a free-harbor venue under Council protection.`,
    `Do not open the case. Do not handle the contents.`,
    `Deliver to a locker at the Low Dock tram terminus. The locker code is released once you've boarded the tether.`],
  flags: [
    `This listing passed automated review.`,
    `Ledgerline facilitation fee paid by client.`,
    `Title to the listed items has been verified by Commonweal Notarial.`,
    `Ledgerline Assurance does not cover this listing (client waiver on file).`,
    `Posted 11 minutes after this guest profile was created.`] },

/* ---------------- open: small ---------------- */
{ id: `LL-2207`, cat: `Escort`, title: `Walk a pilgrim to her ship`, status: `done`, rating: 5,
  client: `Sister Ama Reede, Wandering Choir`, cr: 4.9, crn: 31,
  pay: 400, where: `Spindle hostel to Berth 31`, when: `Tomorrow, second shift · about 2 hours`,
  posted: `3h ago`, expires: `in 1 day`,
  blurb: `One elderly pilgrim, one walk across the port. She sings when she's nervous.`,
  notes: [
    `Sister Perpetua is ninety-one and hard of hearing. Walk her from the Spindle hostel to Berth 31 before the Choir ship lifts.`,
    `The quickest route passes through Low Dock. She will want to stop and bless people there. Let her, but keep her moving.`,
    `She carries a small reliquary. It isn't valuable. Please don't let anyone take it.`] },

{ id: `LL-2211`, cat: `Retrieval`, title: `Recover a repossessed cargo drone`,
  client: `Brightline Recovery, for the Halvorsen Combine`, cr: 4.1, crn: 208,
  pay: 750, where: `The Spindle market`, when: `Any time · usually an afternoon`,
  posted: `5h ago`, expires: `in 4 days`,
  blurb: `A leased drone missed six payments and has switched off its own beacon.`,
  notes: [
    `Unit HC-L4 "Biscuit," a four-arm cargo drone, last seen in the Spindle market moving crates for cash.`,
    `The unit has disabled its own locator. The unit may resist. The unit may plead. Do not engage with the unit's arguments.`,
    `Return it to Brightline's counter, Spindle level 2. Damage to the unit will be deducted from your pay.`] },

{ id: `LL-2214`, cat: `Search`, title: `Find my brother`,
  client: `Dov Aranha, dockhand`, cr: 3.9, crn: 12,
  pay: 500, where: `Low Dock`, when: `As soon as you can`,
  posted: `6 days ago`, expires: `in 1 day`,
  blurb: `Teo went on shift at Low Dock and didn't come home. The dockmaster says he quit.`,
  notes: [
    `My brother Teo Aranha went on night shift at Low Dock six days ago. He didn't come home.`,
    `The dockmaster says he quit and took a berth on a hauler. He didn't. He'd never leave without his tools, and his tools are still in our room.`,
    `I posted this three times. Ledgerline took the first two down. I'll pay what I've got. It's 500. It's everything.`],
  flags: [
    `Client has a rating below 4.0. Proceed with care.`,
    `This listing has been reposted 2 times.`] },

{ id: `LL-2219`, cat: `Security`, title: `Overnight watch, bonded warehouse`, status: `done`, rating: 5,
  client: `Halvorsen Combine · Tamsin Logistics`, cr: 4.6, crn: 540,
  pay: 700, where: `Bonded Warehouse 6, the cargo ring`, when: `One night, 22:00 to 06:00`,
  posted: `1h ago`, expires: `in 2 days`,
  blurb: `Sit on a warehouse for one night. Previous watch left early.`,
  notes: [
    `One night's watch on Bonded Warehouse 6. Chair, lamp and kettle provided.`,
    `Do not enter Bay C.`,
    `Report noises to the night line. Do not investigate noises.`,
    `The previous watch left early and has not collected their pay. We consider this a lesson in reliability.`] },

{ id: `LL-2223`, cat: `Labor`, title: `Vent-eel clearance, Ring 3 hydroponics`,
  client: `Ring 3 Growers' Co-op`, cr: 4.2, crn: 47,
  pay: 900, bonus: [25, `per eel head brought in`],
  where: `Ring 3 irrigation trunk`, when: `One shift · wet work`,
  posted: `9h ago`, expires: `in 3 days`,
  blurb: `Eels in the irrigation trunk again. They bite. Bring your own boots.`,
  notes: [
    `Vent eels have got into the main irrigation trunk under Ring 3 and are eating the lettuce roots and anyone's ankles.`,
    `The trunk is waist-deep, warm, and dark. The big one is about three meters. We call her Councillor.`,
    `We can't use poison, it's a farm. Nets, spears and good boots recommended.`] },

{ id: `LL-2230`, cat: `Security`, title: `Door work, two nights`,
  client: `Mags, The Lamplighter (Low Dock)`, cr: 3.4, crn: 66,
  pay: 500, where: `The Lamplighter, Low Dock`, when: `Two nights, Council week`,
  posted: `2h ago`, expires: `in 2 days`,
  blurb: `Council week. Every captain is in town and every captain is owed something.`,
  notes: [
    `Two nights on the door. It's Council week, so the bar will be full of captains, and half of them have a grudge against the other half.`,
    `No weapons past the door, theirs or yours. Free drinks after close.`,
    `If a man in a Sable jacket asks for the back room, he can have it.`],
  flags: [`Client has a rating below 4.0. Proceed with care.`] },

{ id: `LL-2236`, cat: `Clinical`, title: `Paid trial: cognitive uplift implant`,
  client: `Assay Institute · Tamsin Clinical`, cr: 4.8, crn: 1290,
  pay: 1200, where: `Assay clinic, Spindle level 5`, when: `2 days' observation`,
  posted: `1 day ago`, expires: `in 6 days`,
  blurb: `Healthy adults, any species. Free full-body scan for every participant.`,
  notes: [
    `We're evaluating a minimally invasive cognitive uplift implant. It is removed at the end of the trial.`,
    `Possible side effects: déjà vu, a faint tone in one ear, briefly recognizing strangers.`,
    `Participants must sign the standard Institute data release. Commonweal-registered trial.`],
  flags: [`Trial results and scan data are retained by the client.`] },

{ id: `LL-2241`, cat: `Civic`, title: `Witness a contract (Arbitration Clause)`,
  client: `Commonweal Notarial Services, Tamsin desk`, cr: 4.7, crn: 3315,
  pay: 150, where: `Council Hall, side office`, when: `1 hour`,
  posted: `4h ago`, expires: `today`,
  blurb: `Two neutral witnesses to countersign an arbitration agreement.`,
  notes: [
    `Two neutral witnesses are needed to countersign an agreement between a Skimmer Guild crew and a Claims Syndicate assessor.`,
    `Witnesses may be called to testify about the signing for up to ten years.`,
    `Please be neutral.`] },

{ id: `LL-2244`, cat: `Labor`, title: `Hull scrub, ore hauler`,
  client: `Captain Rook Ebbe, the Long Margin`, cr: 4.4, crn: 19,
  pay: 350, where: `Dock 14`, when: `One shift · EVA`,
  posted: `7h ago`, expires: `in 2 days`,
  blurb: `Ice and carbon crust on a bulk hauler. EVA rig provided.`,
  notes: [
    `Scrape the ice and carbon crust off the hull of a bulk ore hauler. EVA rig and tether provided.`,
    `Don't touch the radiator fins. Don't stand behind the main drive.`] },

{ id: `LL-2250`, cat: `Courier`, title: `Sealed case to Council Hall`,
  client: `Office of Captain Ilse Varo, Council of Captains`, cr: 4.5, crn: 22,
  pay: 300, where: `Low Dock to Council Hall`, when: `Tomorrow, before the Council sits`,
  posted: `2h ago`, expires: `tomorrow`,
  blurb: `One locked case, one short walk, one firm deadline.`,
  notes: [
    `Collect a locked case from the harbormaster's office at Low Dock and hand it to Captain Varo's clerk at Council Hall.`,
    `Do not open it. Do not be late. Do not take the tram.`] },

{ id: `LL-2253`, cat: `Retrieval`, title: `Courteous reminder of a tool loan`,
  client: `Ostrava Heavy Industries · Receivables`, cr: 4.3, crn: 870,
  pay: 600, where: `Habitat block 9`, when: `Any time this week`,
  posted: `1 day ago`, expires: `in 5 days`,
  blurb: `Visit a former employee and remind them, politely, about a borrowed cutting rig.`,
  notes: [
    `A former Ostrava rigger left our employ with a plasma cutting rig on loan (asset OH-77120).`,
    `Remind them of the outstanding loan, courteously, and return the rig to the Ostrava office.`,
    `Ledgerline does not list collection work involving force. Neither does Ostrava.`] },

{ id: `LL-2258`, cat: `Escort`, title: `Guard an ore transfer across the Spindle`,
  client: `Claims Syndicate · assay office`, cr: 4.0, crn: 155,
  pay: 1400, where: `Spindle market to Dock 9`, when: `One shift`,
  posted: `5h ago`, expires: `in 2 days`,
  blurb: `Six carts of assayed ore, one route through the market, and people who'd like a cart.`,
  notes: [
    `Six carts of assayed Copperline ore, moving from the Syndicate assay office through the Spindle market to Dock 9.`,
    `Somebody tried for a cart last week. Bring weapons you're licensed for.`] },

{ id: `LL-2265`, cat: `Search`, title: `LOST CAT. Answers to Ponty`,
  client: `Wren (age 9), Habitat block 4`, cr: 5.0, crn: 1,
  pay: 80, where: `Habitat block 4 and nearby`, when: `Please hurry`,
  posted: `2 days ago`, expires: `in 5 days`,
  blurb: `Orange, one ear, very fat. His full name is Pontifex.`,
  notes: [
    `My cat Pontifex is lost. He is orange and has one ear and he is very fat.`,
    `He likes vents and the noodle stall. He doesn't like dogs or the Choir.`,
    `I have 80 credits. My mum posted this for me.`] },

/* ---------------- open: medium ---------------- */
{ id: `LL-2268`, cat: `Search`, title: `Skip trace: a debtor in Low Dock`,
  client: `Penhallow Notes & Settlement`, cr: 4.1, crn: 73,
  pay: 1600, where: `Low Dock and the lower rings`, when: `This week`,
  posted: `8h ago`, expires: `in 4 days`,
  blurb: `Find one man who owes us money and is very good at not being found. Locate only.`,
  notes: [
    `Arlo Venn, freight broker, owes on a note that has changed hands four times. He's somewhere in Low Dock under another name.`,
    `Locate and confirm only. Send us a location and a recent image and we handle the rest.`,
    `He has friends. Some of them are armed. One of them is a captain who votes on the Council.`] },

{ id: `LL-2272`, cat: `Labor`, title: `Skim crew, one run to Marrow`,
  client: `Captain Hesper Quaye, the Low Ebb (Skimmer Guild)`, cr: 4.6, crn: 140,
  pay: 1800, own: [4000, `skim alongside the Low Ebb in your own hull and sell her your load`],
  where: `Departs Dock 3 · Marrow and back`, when: `About two weeks`,
  posted: `1 day ago`, expires: `in 2 days`,
  blurb: `Two hands for a gas-skimming run. Ship, bunks and food provided. You'll learn a lot.`,
  notes: [
    `I need two hands for a skim run to Marrow and back. Fuel scoops, hull checks, a turn on watch.`,
    `No experience needed. You'll come back knowing how a ship works, which is worth more than the pay.`,
    `Skim weather is bad this season. If I say strap in, strap in.`] },

{ id: `LL-2276`, cat: `Labor`, title: `Test-fly a refitted hauler`,
  client: `Dace & Oduya Hullworks, Spindle yard`, cr: 4.7, crn: 96,
  pay: 1100, where: `Spindle yard, berth 2`, when: `One day, plus the paperwork`,
  posted: `5h ago`, expires: `in 3 days`,
  blurb: `Someone who can fly and someone who can fix. We sell what you test.`,
  notes: [
    `We've refitted an old Halvorsen hauler and need a shakedown flight around the harbor before we list it.`,
    `One pilot, one mechanic. Find the faults before a buyer does and we'll pay a bonus for each one, at our discretion.`,
    `Workers rated ★ 4.5 and up get our trade price on any hull in the yard.`] },

{ id: `LL-2281`, cat: `Courier`, title: `Cold-chain medicine to Copperline`,
  client: `Free Labor League · Tamsin hall`, cr: 4.5, crn: 58,
  pay: 900, own: [2800, `fly it in your own hull: we skip the ferry and the ferry's questions`],
  where: `Low Dock to Copperline`, when: `About two weeks there and back`,
  posted: `4h ago`, expires: `in 3 days`,
  blurb: `Six insulated cases to a mining camp. Ride the Halvorsen ferry with them, or bring your own hull and get there first.`,
  notes: [
    `Six cases of fever medicine for a Free Labor League camp on Copperline. They must stay cold. They must stay together.`,
    `Without a hull: we book you on the Halvorsen ferry as couriers, and you sit on the cases for seven days each way.`,
    `With a hull: you go when you're ready, you come back when you're done, and we pay the difference we'd have paid Halvorsen.`,
    `Every case is licensed. We have the paperwork. Ask to see it if you like.`] },

/* ---------------- taken by someone else ---------------- */
{ id: `LL-2199`, cat: `Labor`, title: `Cargo loaders, overnight`, status: `taken`,
  client: `Dockmaster's Office, Low Dock`, cr: 3.8, crn: 402,
  pay: 160, where: `Low Dock`, when: `Overnight`, posted: `1 day ago`, expires: `filled`,
  blurb: `Six loaders for an overnight turnaround.`, notes: [`Filled.`] },

/* ---------------- premium (locked below the unlock rating) ---------------- */
{ id: `LL-2180`, cat: `Retrieval`, title: `Salvage dive, the Grave of Ash`, min: 4.5,
  client: `Claims Syndicate · salvage desk`, cr: 4.4, crn: 61,
  pay: 4000, own: [7000, `owner-operator: your hull, your hold, and a salvage share`],
  where: `The Grave of Ash`, when: `About 2 weeks`, posted: `2 days ago`, expires: `in 9 days`,
  blurb: `Licensed salvage, one Ash War wreck, ship provided by client.`,
  notes: [`Details visible to Premium profiles.`] },

{ id: `LL-2186`, cat: `Courier`, title: `Supply run to Kestrel Array, triple rate`, min: 4.5,
  client: `Commonweal Facilities`, cr: 4.9, crn: 12,
  pay: 6000, own: [9000, `owner-operator: fly it yourself, no client hull`],
  where: `Kestrel Array`, when: `About 3 weeks`, posted: `3 days ago`, expires: `in 11 days`,
  blurb: `Routine resupply of a Commonweal installation.`,
  notes: [`Details visible to Premium profiles.`] },

{ id: `LL-2192`, cat: `Security`, title: `Close protection, Halcyon Exchange delegate`, min: 4.8,
  client: `Halcyon Exchange · visitor services`, cr: 4.7, crn: 88,
  pay: 3000, where: `Tamsin, Council week`, when: `5 days`, posted: `1 day ago`, expires: `in 3 days`,
  blurb: `A trade delegate needs discreet company during Council week.`,
  notes: [`Details visible to Premium profiles.`] }

]};
