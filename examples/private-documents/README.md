# The letter you won’t upload

Your insurance claim was denied. **Does the appeal have to arrive by the deadline, or is a postmark enough?** The answer is buried in a letter with your member number and details of care. Vulcaris lets you check the original page without sending the letter to a cloud service.

**[Download the fictional two-page letter](https://raw.githubusercontent.com/bryanbans/Vulcaris/main/examples/private-documents/claim-decision.pdf)** · [View on GitHub](claim-decision.pdf)

Turn on **Offline Lock**, drop the PDF into **Chat** and ask this question.

> Why was this claim denied and when must the appeal arrive? Quote the exact sentence for each with its page number.

<p align="center">
  <picture>
    <source media="(max-width: 600px)" srcset="../../docs/images/notice-small.webp">
    <img src="../../docs/images/notice.webp" alt="Vulcaris Studio with Offline Lock on. Qwen 2.5 Coder 7B cites the missing referring provider’s order on page 1 and the December 18, 2026 receipt deadline on page 2.">
  </picture>
</p>

**Open the second citation → View original PDF page.** The model gave the right date but left out the very next sentence. In this sample, the postmark doesn’t count. That distinction could change when you send the appeal.

The model paraphrased both passages despite the request for quotes. In one automated Studio run with Qwen 2.5 Coder 7B already loaded, attaching the PDF, getting the answer and opening both original pages took **9.3 seconds** on an RTX 5070 Ti.

<details>
<summary><strong>Reveal the two passages and compare models</strong></summary>

- **Page 1** — “The submitted claim was missing the referring provider’s order.”
- **Page 2** — “We must receive your appeal by December 18, 2026. The date on the postmark does not determine receipt.”

In one Qwen 2.5 Coder 1.5B run, the answer included the date but no clickable citations and confused the service date with the submission date. For this job we’d choose the 7B run and verify both pages.

To test your models, ask for just the receipt deadline. In **Power → Chat → Make a benchmark**, confirm the PDF is attached and enter `deadline = December 18, 2026` as the check. Compare the same question on two installed models. The field check scores the date. Open the citations separately to check the evidence.

</details>
