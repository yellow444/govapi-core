# Viet Nam · Huế municipal field reports

Individuals and organizations can report local issues, such as damaged street equipment, through Hue-S. In the app, select **Phản ánh hiện trường**, describe the issue, place it on the map and follow the prompts to submit. The city provides a VNeID sign-in guide. The app can notify the reporter of a result and accepts satisfaction ratings. Core reads a public report selected by an operator. The city may withhold reports from publication. [City service overview](https://tuongtac.hue.gov.vn/gioi-thieu.html) · [Municipal app guide](https://tuongtac.hue.gov.vn/UploadFiles/Tai_lieu_huong_dan_su_dung_HUE-S.pdf) · [VNeID sign-in instructions](https://dx.hue.gov.vn/Portals/0/FileUpload/SuKien/25122025113306_H%C6%B0%E1%BB%9Bng%20d%E1%BA%ABn%20C%C3%A0i%20%C4%91%E1%BA%B7t%20Hue-S.pdf)

## Read a report

1. Choose a public report on the city portal. Copy the decimal digits after the final `-a` and before `.html` in the report URL. [Huế public field reports](https://tuongtac.hue.gov.vn/)
2. Save the following configuration outside both repositories. Replace the placeholder with those digits.

   ```json
   {"vn":{"my-report":"<public report number>"}}
   ```

3. Run `python serve.py --plugin plugins/vn.json --status-config <absolute-local-file>`. In the interface choose **Viet Nam**, choose **my-report**, then click **Check status**. A local MCP client can call `get_provider_status(country="vn", alias="my-report")`. The GET reads the public HTML page without an account or key.
4. **Field report received** corresponds to the explicit city status *Phản ánh đã được tiếp nhận*. **Field report not accepted** means Huế published a reason for declining intake under *Lý do không tiếp nhận*. **Handling result published** requires a response in the city's *Kết quả xử lý* section. For this outcome `processing_date` is the calendar date labelled *Ngày xử lý*. The city separately displays the handling deadline and original submission time. A published response can explain a decision or the steps taken. Physical repair and the reporter's satisfaction are separate outcomes.

The reader returns the milestone, available processing date and attribution. Report text, photographs, locations, names, comments and the upstream number stay outside the result. An unrecognized stage or unavailable public page produces an unavailable result.

## Observe one report in Bell

1. Keep Core running. In the Bell checkout, replace the port and paths below with local values. Keep the organization's database and export outside both repositories.

   ```text
   python bell.py --public-case vn --reference my-report --environment prod --organization civic-team --core-port <port> --db <local-database> --output <local-feed.json>
   ```

2. Poll using the same command. Bell records when this organization first observed each supported milestone for the fixed report. An unchanged status produces one entry across repeated polls.
3. Restart Core with its original arguments and `--bell-feed <local-feed.json>`. A bot can read that archive with `list_notifications(country="vn", reference="my-report")`. Bell's observation time is taken from the local clock. The city's own app delivers its notifications directly to the reporter.

## Free alternatives and reuse

Huế provides the public website and the city IOC lists its Hue-S app as free. A public licence for the deployed Hue-S code or the full report texts has not been verified. Outside Huế, mySociety's FixMyStreet offers public reporting, tracking and email or RSS alerts. Its default software licence is AGPL-3.0-or-later. Its use by Huế has not been established. [City portal](https://tuongtac.hue.gov.vn/) · [Hue-S App Store listing](https://apps.apple.com/vn/app/hue-s/id1525874768) · [FixMyStreet source](https://github.com/mysociety/fixmystreet) · [FixMyStreet licence](https://github.com/mysociety/fixmystreet/blob/master/LICENSE.txt)
