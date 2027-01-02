# Releasing the Android app on Google Play

Nothing is published without the owner's yes. Google's rules were read on 2 January 2027; the links
at the end are the source if something here looks out of date.

## Order
1. Merge and **deploy the server and website first**. The app needs `/delete-account`, blocking and
   the new photo cleaning to be live.
2. Raise `version:` in `mobile/pubspec.yaml` (Google refuses a number after the `+` it has seen), then
   run `mobile/tool/build_release.sh`. It builds and checks the `.aab` (Google Play) and `.apk` (website).
3. Install that `.apk` on a real phone and go through "Try on a phone" below.
4. In the Play Console: create the app, fill in the forms below, upload the `.aab` to **Internal
   testing**, and install it from there.
5. **Closed testing:** our account is personal and newer than 13 November 2023, so Google wants at least
   12 testers who stay opted in for 14 days in a row. Invite about 20, because people drop out.
6. Apply for production access. Google asks what testers said and what changed, so keep notes.

## The upload key
`~/keystores/maritcho-upload.jks` and `maritcho-upload.properties` on the owner's computer, not in git.
Keep a copy of both somewhere else. Accept **Play App Signing**: then a lost upload key can be replaced.
The Play version and the website `.apk` get different signatures, so one can't update the other.

## Store listing
| Field | Text |
| :--- | :--- |
| App name (30) | Maritcho: Find Skilled Work |
| Short description (80) | Find trusted workers nearby, or get hired for the work you already know. |
| Category | Business |
| Icon, 512 x 512 | `mobile/assets/brand/app_icon_white_bg.png` |
| Feature graphic, 1024 x 500 | To make |
| Phone screenshots, at least 2 | To take from the release build, with made-up people |

Full description:

> Your skills are your CV.
>
> Maritcho connects people in Zimbabwe who need work done with skilled workers nearby: plumbing,
> electrical, solar, welding, building, painting and more.
>
> Need work done? Post the job, see workers near you with their ratings and ID checks, agree the price
> and sign off when you are happy.
>
> Looking for work? Show what you can do, with no certificates needed. See jobs near you, send your
> price, and build a record of finished jobs and reviews.
>
> - Reviews from both sides, shown together
> - ID and police clearance checked by our team
> - Your address is shared only with the worker you hire
> - Keeps working when the signal drops, and sends your work later
> - Report or block anyone
>
> You pay each other directly. Maritcho does not hold your money.

## Forms
| Form | Answer |
| :--- | :--- |
| Privacy policy | `https://maricho.restk.tech/privacy`. The contact address is in its last section |
| Delete account link | `https://maricho.restk.tech/delete-account` |
| Ads | No |
| Sign-in details for reviewers | One client and one worker account on the live site. Put the passwords only in the Play Console |
| Target audience | 18 and over |
| Content rating | People can talk to each other and share location with someone they hire; no violence, gambling or sexual content |
| Financial features | None: no payments in the app |
| Payments policy | Work at someone's home is a physical service, so Google's billing isn't needed. Premium is not sold or advertised in the app; keep it that way |

### Data safety
Encrypted on the way: yes. People can ask for deletion: yes. Nothing is sold.

| Data | Collected | Required | Why |
| :--- | :--- | :--- | :--- |
| Name, phone number | Yes | Yes | Account, and contact between the two sides of a job |
| Address | Yes | For posting a job | Shared with the hired worker |
| Precise and approximate location | Yes | No | Only when "Use my location" is tapped |
| Photos | Yes | No | Work photos, job photos, ID documents |
| Messages in the app | Yes | No | Chat about a job |
| Other user content (reviews, job descriptions, references) | Yes | No | How the app works |
| User IDs, app activity | Yes | Yes | Signing in, counting visits |

Map pictures come from OpenStreetMap, which sees the phone's internet address and the area viewed.

## Try on a phone
1. Install, sign up as a worker, close the app, open it: still signed in.
2. Post a job as a client, hire the worker, chat, sign off, review.
3. Flight mode: open the app, take an "after" photo, turn the connection on: it is sent.
4. Sign out, sign in as someone else: nothing of the first person is left.
5. Report and block someone.
6. Delete an account, then try to sign in with it.
7. Terms and Privacy Policy open from Welcome, sign-up and Account.
8. Large letters in the phone's settings; a small phone.

## Google's pages
[Target version](https://support.google.com/googleplay/android-developer/answer/11926878) ·
[Account deletion](https://support.google.com/googleplay/android-developer/answer/13327111) ·
[User content](https://support.google.com/googleplay/android-developer/answer/9876937) ·
[Payments](https://support.google.com/googleplay/android-developer/answer/9858738) ·
[Testing for new accounts](https://support.google.com/googleplay/android-developer/answer/14151465) ·
[Forms and privacy policy](https://support.google.com/googleplay/android-developer/answer/9859455)
