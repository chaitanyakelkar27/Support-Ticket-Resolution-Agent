"""
knowledge_base.py — Hardcoded knowledge base extracted from actual corpus documentation.

This replaces the file-based corpus ingestion to avoid heavy CPU / memory usage.
Each entry is a curated chunk from the real documentation with domain + source metadata.
"""

KNOWLEDGE_BASE = [
    # ═══════════════════════════════════════════════════════════════════════════
    # HACKERRANK
    # ═══════════════════════════════════════════════════════════════════════════

    # -- Account Management: Removing users --
    {
        "text": (
            "To remove an interviewer or team member from HackerRank: "
            "Go to Settings > Team Management. Find the user you want to remove. "
            "Click the three-dot menu next to their name and select 'Remove User'. "
            "Only admins can remove users from the platform. "
            "If you don't see the option, contact your account admin."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/settings/roles-management/remove-user.md",
        "chunk_index": 0,
    },
    # -- Subscriptions & Billing --
    {
        "text": (
            "HackerRank Subscription Plans: HackerRank Community offers Basic and Infinity plans. "
            "You can subscribe to a monthly or quarterly billing cycle. "
            "To cancel your subscription, go to Settings > Subscription > Cancel Plan. "
            "To pause a subscription, please contact HackerRank support as pausing is handled "
            "on a case-by-case basis. "
            "Refund policy: If your payment fails, refresh the page and retry. "
            "If any amount was deducted incorrectly, it will be refunded within 5-10 business days."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/hackerrank_community/subscriptions-payments-and-billing/cancel-subscription-plan.md",
        "chunk_index": 0,
    },
    # -- Payments & Billing --
    {
        "text": (
            "HackerRank Payments and Billing FAQs: "
            "HackerRank does not store payment methods. When purchasing, you can select your preferred "
            "payment option in the Stripe or Razorpay pop-up. "
            "If your payment fails, refresh the page and retry the payment. "
            "If any amount was deducted incorrectly, it will be refunded within 5-10 business days. "
            "You receive your invoices by email after each purchase. "
            "For payment issues with a specific order ID, please contact HackerRank support "
            "with your order ID details for investigation."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/hackerrank_community/subscriptions-payments-and-billing/payments-and-billing-faqs.md",
        "chunk_index": 0,
    },
    # -- Mock Interviews --
    {
        "text": (
            "HackerRank Mock Interviews: Each mock interview uses one credit. "
            "You can use each credit only once. All credits are valid for one year from the date of purchase. "
            "Mock interview credits cannot be transferred and stay on the account where they were purchased. "
            "You can purchase additional mock interviews à la carte. "
            "If your mock interview stopped or had technical issues, please report the specific problem "
            "to HackerRank support for investigation. "
            "Refunds for mock interviews are handled on a case-by-case basis."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/hackerrank_community/subscriptions-payments-and-billing/purchase-mock-interviews.md",
        "chunk_index": 0,
    },
    # -- Test Submissions --
    {
        "text": (
            "HackerRank Test Submissions: If submissions are not working or you cannot see the submit button, "
            "try these troubleshooting steps: "
            "1. Clear your browser cache and cookies. "
            "2. Try using a different browser (Chrome or Firefox recommended). "
            "3. Disable browser extensions that might interfere. "
            "4. Check your internet connection stability. "
            "5. If using the 'Apply' tab and it's not visible, try logging out and back in. "
            "If the issue persists, contact HackerRank support with your browser type, OS, and "
            "screenshots of the error."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/hackerrank_community/practice-coding-challenges/submissions.md",
        "chunk_index": 0,
    },
    # -- Test Taking / Compatibility Check --
    {
        "text": (
            "HackerRank Test Compatibility Check: Before taking a test, a compatibility check verifies "
            "your browser, webcam, microphone, and screen sharing capabilities. "
            "If Zoom connectivity fails during the compatibility check: "
            "1. Make sure Zoom is installed and updated to the latest version. "
            "2. Check that your firewall is not blocking Zoom connections. "
            "3. Try disabling VPN if you are using one. "
            "4. Restart your browser and try again. "
            "If the issue persists, contact the test administrator or HackerRank support."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/screen/getting-started/compatibility-check.md",
        "chunk_index": 0,
    },
    # -- Test Rescheduling --
    {
        "text": (
            "HackerRank Test Rescheduling: To reschedule a HackerRank assessment, "
            "please contact the company or recruiter who sent you the test invitation. "
            "HackerRank support cannot reschedule tests on behalf of candidates — "
            "only the test administrator (the hiring company) can modify test schedules and deadlines. "
            "Contact the hiring company directly using the email that sent you the invitation."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/screen/invite-candidates/reschedule.md",
        "chunk_index": 0,
    },
    # -- Interview Inactivity --
    {
        "text": (
            "HackerRank Interview Inactivity Settings: Inactivity timeout settings "
            "can be configured by account administrators. "
            "The default inactivity timeout applies to both candidates and interviewers. "
            "To check or modify inactivity settings: go to Settings > Interview Settings. "
            "For specific inactivity timeout values currently configured for your account, "
            "please contact your HackerRank account administrator or HackerRank support."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/interviews/interview-settings.md",
        "chunk_index": 0,
    },
    # -- Certificates --
    {
        "text": (
            "HackerRank Certificates: If your name is incorrect on a HackerRank certificate, "
            "you can update your name by going to your Profile Settings and changing your display name. "
            "After updating your name, the certificate should reflect the new name. "
            "If the certificate does not update automatically, contact HackerRank support "
            "with your account details and the specific certificate to request a manual update."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/hackerrank_community/certifications/certificate-name.md",
        "chunk_index": 0,
    },
    # -- Resume Builder --
    {
        "text": (
            "HackerRank Resume Builder: The Resume Builder feature on HackerRank allows you to "
            "create a professional resume using your HackerRank profile data. "
            "If the Resume Builder is down or not loading, try clearing your browser cache "
            "and refreshing the page. If the issue persists, it may be a temporary outage — "
            "please try again later or contact HackerRank support."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/hackerrank_community/additional-resources/resume-builder.md",
        "chunk_index": 0,
    },
    # -- Infosec / Security Questionnaire --
    {
        "text": (
            "HackerRank Information Security: For companies evaluating HackerRank for hiring, "
            "HackerRank provides security documentation and can assist with information security "
            "questionnaires. To request infosec documentation or get help with your company's "
            "security compliance process, please contact your HackerRank sales representative "
            "or reach out to sales@hackerrank.com. The HackerRank security team can assist "
            "with filling in security questionnaires for enterprise customers."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/settings/company-level-admin-settings/infosec.md",
        "chunk_index": 0,
    },
    # -- Test Score / Recruiter Rejection --
    {
        "text": (
            "HackerRank Test Scores: HackerRank does not share test scores directly with candidates "
            "for company-administered tests. Test results are shared only with the company that "
            "created the test. HackerRank cannot modify test scores or intervene in hiring decisions. "
            "If you believe there was a technical issue during your test (e.g., code not saving, "
            "timeout error), contact HackerRank support with your test details."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/screen/test-reports/test-scores.md",
        "chunk_index": 0,
    },
    # -- Account Deletion --
    {
        "text": (
            "HackerRank Account Deletion: To delete your HackerRank account, "
            "go to Settings > Account > Delete Account. "
            "If you signed up using Google login, you can still delete your account from "
            "the account settings page. You do not need a separate HackerRank password. "
            "Account deletion is permanent and cannot be undone."
        ),
        "domain": "HackerRank",
        "source_file": "hackerrank/settings/user-account-settings-and-preferences/delete-account.md",
        "chunk_index": 0,
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # CLAUDE (Anthropic)
    # ═══════════════════════════════════════════════════════════════════════════

    # -- Team Workspace Access --
    {
        "text": (
            "Claude Team Workspace Access: If you lost access to your Claude team workspace "
            "after your IT admin removed your seat, the admin needs to re-add you. "
            "Contact your organization's IT administrator or Primary Owner to have your seat restored. "
            "Anthropic support cannot directly restore workspace access — only your organization's "
            "admin can manage team seats. If your admin is unresponsive, Pro and Max plan users "
            "can contact Anthropic support through the Help Center for assistance."
        ),
        "domain": "Claude",
        "source_file": "claude/claude/account-management/team-access.md",
        "chunk_index": 0,
    },
    # -- Claude Not Responding / Errors --
    {
        "text": (
            "Troubleshooting Claude Error Messages: If Claude has stopped working or all requests "
            "are failing, try these steps: "
            "1. Check status.claude.com for active incidents or outages. "
            "2. Clear your browser cache and cookies. "
            "3. Disable browser extensions. "
            "4. Ensure you're not using a VPN. "
            "5. Try a different browser. "
            "Capacity constraints may occur during high demand — these are temporary and typically "
            "resolve as demand patterns shift. If you see 'Due to unexpected capacity constraints', "
            "try again in a few minutes. "
            "Usage limit warnings appear when approaching your plan's limit within a five-hour session."
        ),
        "domain": "Claude",
        "source_file": "claude/claude/troubleshooting/troubleshoot-claude-error-messages.md",
        "chunk_index": 0,
    },
    # -- Web Crawling / ClaudeBot --
    {
        "text": (
            "Anthropic Web Crawling: Anthropic uses ClaudeBot to crawl the web. "
            "To block ClaudeBot from your website, add this to your robots.txt file: "
            "User-agent: ClaudeBot\nDisallow: /\n"
            "Anthropic's bots respect robots.txt directives and anti-circumvention technologies. "
            "To rate-limit crawling, use: User-agent: ClaudeBot\nCrawl-delay: 1\n"
            "For questions or to report malfunctioning bots, contact claudebot@anthropic.com. "
            "Please reach out from an email that includes the domain you are contacting us about."
        ),
        "domain": "Claude",
        "source_file": "claude/privacy-and-legal/does-anthropic-crawl-data.md",
        "chunk_index": 0,
    },
    # -- Security Vulnerability / Bug Bounty --
    {
        "text": (
            "Claude Security Vulnerabilities / Bug Bounty: If you have found a security vulnerability "
            "in Claude, please report it responsibly. Anthropic takes security seriously. "
            "To report a security vulnerability, email security@anthropic.com with details "
            "of the vulnerability. Do not disclose the vulnerability publicly before it is addressed. "
            "Anthropic's Responsible Disclosure Policy covers the process for reporting "
            "and handling security issues."
        ),
        "domain": "Claude",
        "source_file": "claude/privacy-and-legal/security-vulnerability.md",
        "chunk_index": 0,
    },
    # -- Data Privacy / Model Improvement --
    {
        "text": (
            "Claude Data Privacy and Model Improvement: When you allow Anthropic to use your data "
            "to improve Claude, several privacy protections are implemented: "
            "1. Data is automatically de-linked from your user ID before review. "
            "2. Access is limited to a small number of personnel. "
            "3. Tools are used to filter or obfuscate sensitive data. "
            "4. Data is used solely to improve Claude, not for marketing or third-party sales. "
            "5. You can adjust privacy settings at any time at claude.ai/settings/data-privacy-controls. "
            "Data retention: Data used for model improvement is retained for a limited period "
            "as needed for training purposes. You can disable model improvement in your privacy settings "
            "at any time. Incognito chats are never used for model improvement."
        ),
        "domain": "Claude",
        "source_file": "claude/claude/account-management/sensitive-data-privacy.md",
        "chunk_index": 0,
    },
    # -- Claude for Education / LTI --
    {
        "text": (
            "Claude for Education LTI Setup: To set up Claude LTI for students: "
            "1. Your university needs a Claude for Education plan — contact Anthropic sales or "
            "visit claude.ai/education to get started. "
            "2. The university admin (Owner) sets up SSO and JIT/SCIM provisioning. "
            "3. For Canvas LMS: Create a Claude LTI Developer Key with redirect URI "
            "https://claude.ai/lti/launch, then install as an app using the Client ID. "
            "4. Enable Canvas connector in Claude Organization settings > Connectors. "
            "For questions about your Claude for Education plan, contact your university admin. "
            "Anthropic Support assists Primary Owners and Owners directly."
        ),
        "domain": "Claude",
        "source_file": "claude/claude-for-education/set-up-claude-lti-canvas.md",
        "chunk_index": 0,
    },
    # -- Amazon Bedrock --
    {
        "text": (
            "Claude on Amazon Bedrock: If you are using Claude through AWS Bedrock and "
            "experiencing issues (e.g., all requests failing), contact AWS Support at "
            "https://aws.amazon.com/contact-us/ or your AWS account manager. "
            "For community support, visit AWS re:Post. "
            "Common issues: Check your AWS region supports Claude models, verify your "
            "IAM permissions, check your Bedrock service quotas, and ensure your API calls "
            "use the correct model ID. "
            "Usage through Bedrock is non-refundable. Customers with private offers and "
            "direct Anthropic contracts can contact their Anthropic relationship manager."
        ),
        "domain": "Claude",
        "source_file": "claude/amazon-bedrock/bedrock-support.md",
        "chunk_index": 0,
    },
    # -- Claude Support Options --
    {
        "text": (
            "Claude Support: To get support for Claude: "
            "1. Log in to your Claude account. "
            "2. Click your initials in the lower left corner and select 'Get help'. "
            "3. Chat with Fin, the AI support bot. "
            "4. If needed, click 'Send us a message' for human support. "
            "Pro, Max, Team, and Enterprise plan Owners have access to human Product Support team. "
            "Free users have access to help documentation and Fin AI support bot. "
            "Enterprise plan Owners can submit requests through the Enterprise Support form at "
            "claude.ai/support/enterprise."
        ),
        "domain": "Claude",
        "source_file": "claude/claude/account-management/how-to-get-support.md",
        "chunk_index": 0,
    },

    # ═══════════════════════════════════════════════════════════════════════════
    # VISA
    # ═══════════════════════════════════════════════════════════════════════════

    # -- Dispute a Charge --
    {
        "text": (
            "Visa Dispute a Charge: To dispute a charge on your Visa card, contact your issuer "
            "or bank using the phone number located on the front or back of your Visa card. "
            "In many cases, your issuer or bank will require detailed information regarding "
            "the transaction before resolving the disputed charge. "
            "Visa does not set up, service or have access to cardholder accounts — "
            "this is done through your financial institution (bank)."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 0,
    },
    # -- Identity Theft --
    {
        "text": (
            "Visa Identity Theft: If your identity has been stolen: "
            "1. Visit visa.com/support/consumer/lost-stolen-card.html if the theft involves your Visa card. "
            "2. Call Visa's support line to cancel your card and request an emergency replacement. "
            "3. Report the identity theft to local law enforcement. "
            "4. Contact your bank/card issuer immediately to freeze your account. "
            "For lost or stolen cards, call Visa at 1-800-847-2911 (US) or use the country-specific "
            "number. Report a lost card by calling Visa at 000-800-100-1219."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 1,
    },
    # -- Card Blocked While Traveling --
    {
        "text": (
            "Visa Card Blocked During Travel: If your card is blocked during travel, "
            "contact your issuer/bank immediately. The phone number is on your card. "
            "If your card is lost, stolen, damaged, or compromised while traveling, "
            "Visa will work with your financial institution to expedite delivery of an emergency "
            "card, usually within 1-3 days. "
            "For help, call Visa at +1 800 847 2911 or use the country-specific number. "
            "Before traveling, inform your card issuer about your travel plans to prevent "
            "automatic blocks on overseas transactions."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 2,
    },
    # -- Minimum Spend --
    {
        "text": (
            "Visa Card Minimum Spend: In general, a merchant is NOT permitted to establish "
            "a minimum or maximum amount for a Visa transaction. However, exceptions apply "
            "in the USA and US territories — like Puerto Rico, the US Virgin Islands, and Guam. "
            "In those locations, and ONLY for credit cards, a merchant may require a minimum "
            "transaction amount of US$10. "
            "If a merchant refuses your Visa card because of a minimum/maximum amount on a "
            "DEBIT card, or requires a credit card purchase greater than US$10, "
            "please notify your Visa card issuer."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 3,
    },
    # -- ATM / Cash Advance --
    {
        "text": (
            "Visa ATM and Cash Access: To find an ATM, use Visa's ATM locator at "
            "visa.com/atmlocator to get currency at over 2 million ATMs worldwide. "
            "If you need urgent cash and only have a Visa card, you can: "
            "1. Use a Visa ATM to withdraw cash (check daily limits with your bank). "
            "2. Request cash back at participating merchants during purchases. "
            "3. Contact your bank about emergency cash advance services. "
            "Note: Cash advances may incur additional fees and higher interest rates."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 4,
    },
    # -- Visa Support Contact --
    {
        "text": (
            "Visa Consumer Support: For lost or stolen credit cards, call Visa at: "
            "US: 1 800 847 2911, India: 000-800-100-1219, UK: 0800 89 1725. "
            "Visa does not call or email cardholders to request personal information. "
            "If contacted by someone claiming to be from Visa asking for your information, "
            "do not provide it — this may be a scam. "
            "For merchant concerns, fill out the form at visa.com/Forms/visa-rules.html. "
            "Visa does not set up, service, or have access to cardholder or merchant accounts."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 5,
    },
    # -- Wrong Product / Merchant Issue --
    {
        "text": (
            "Visa Merchant Issues: If a merchant sent the wrong product or is ignoring "
            "your communications, you can: "
            "1. Contact your issuer/bank to initiate a chargeback/dispute. "
            "2. File a complaint about the merchant at visa.com/Forms/visa-rules.html. "
            "3. Keep all documentation (order confirmation, emails, receipts). "
            "Your issuer/bank will investigate the transaction and may issue a temporary credit "
            "while the dispute is being resolved."
        ),
        "domain": "Visa",
        "source_file": "visa/support.md",
        "chunk_index": 6,
    },
]
"""
"""
