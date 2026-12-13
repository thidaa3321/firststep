/* Shared wording: [English, Khmer]. */
const STATUS = {
  received: ["Submitted", "បានដាក់ស្នើ"],
  acknowledged: ["Accepted by commune", "ឃុំ ឬសង្កាត់បានទទួលយក"],
  review: ["In review", "កំពុងពិនិត្យ"],
  missing: ["Action needed", "ត្រូវបំពេញបន្ថែម"],
  ready: ["Ready for collection", "អាចមកទទួលបាន"],
  collected: ["Collected", "បានទទួលរួច"],
  withdrawn: ["Withdrawn", "បានដកសំណើ"],
  duplicate: ["Already requested", "បានស្នើសុំរួចហើយ"],
  conflict: ["Already requested", "មានសំណើរួចហើយ"],
  rejected: ["Not verified", "មិនអាចផ្ទៀងផ្ទាត់"],
};

const EVENTS = {
  received: ["Approval recorded and request submitted", "បានកត់ត្រាការយល់ព្រម និងដាក់ស្នើសំណើ"],
  acknowledged: ["The commune office accepted your request", "ឃុំ ឬសង្កាត់បានទទួលយកសំណើរបស់អ្នក"],
  review: ["MOI released the approved data to the commune", "MOI បានផ្តល់ទិន្នន័យដែលបានអនុញ្ញាតទៅឃុំ ឬសង្កាត់"],
  missing: ["More information or a document requested", "សូមផ្តល់ព័ត៌មាន ឬឯកសារបន្ថែម"],
  name_submitted: ["Baby’s name sent to the commune", "បានផ្ញើឈ្មោះទារកទៅឃុំ ឬសង្កាត់"],
  uploaded: ["Document sent to the officer", "បានដាក់ឯកសារឱ្យមន្ត្រីពិនិត្យ"],
  accepted: ["Officer accepted what you sent", "មន្ត្រីបានទទួលយកព័ត៌មាន ឬឯកសាររបស់អ្នក"],
  ready: ["Certificate issued for each child", "បានចេញសំបុត្រកំណើតសម្រាប់កូនម្នាក់ៗ"],
  collected: ["Collection confirmed by the commune", "ឃុំ ឬសង្កាត់បានបញ្ជាក់ការប្រគល់"],
  withdrawn: ["Parent withdrew approval", "ឪពុកម្តាយបានដកការយល់ព្រម"],
  duplicate: ["Request closed. This child was already requested", "បានបិទសំណើ។ កូននេះត្រូវបានស្នើសុំរួចហើយ"],
  conflict: ["Request closed because an earlier application is active", "បានបិទសំណើ ព្រោះមានសំណើមុនកំពុងដំណើរការ"],
  rejected: ["Request closed. We could not verify the birth notice for this parent", "បានបិទសំណើ។ មិនអាចផ្ទៀងផ្ទាត់លិខិតជូនដំណឹងកំណើតសម្រាប់ឪពុកម្តាយនេះបានទេ"],
};

const ERRORS = {
  service_error: ["The service is unavailable. Please try again.", "សេវាមិនអាចប្រើបាន។ សូមព្យាយាមម្តងទៀត។"],
  session_expired: ["Your session has expired. Sign in again.", "សូមចូលប្រើម្តងទៀត។"],
  pin_wrong: ["Wrong PIN. Try again.", "លេខ PIN មិនត្រឹមត្រូវ។ សូមព្យាយាមម្តងទៀត។"],
  pin_invalid: ["Enter the sample PIN shown above.", "សូមបញ្ចូលលេខ PIN គំរូដែលបានបង្ហាញ។"],
  login_failed: ["Sign-in failed.", "ការចូលប្រើបរាជ័យ។"],
  already_open: ["There is already a request for this notice. Open it in My requests.", "មានសំណើសម្រាប់លេខនេះរួចហើយ។ សូមបើកសំណើរបស់ខ្ញុំ។"],
  invalid_request: ["Check the tracking numbers. They look like BIRTH-NOTICE-0007, one per child.", "សូមពិនិត្យលេខតាមដាន។ កូនម្នាក់ត្រូវមានលេខដាច់ដោយឡែក។"],
  bad_child_name: ["Enter a surname and a given name: letters, spaces, hyphens or apostrophes, up to 100 characters each.", "សូមបំពេញនាមត្រកូល និងនាមខ្លួនឱ្យបានត្រឹមត្រូវ (មិនលើស ១០០ តួអក្សរ)។"],
  bad_file: ["Choose a PDF, JPG or PNG up to 5 MB.", "សូមជ្រើសរើសឯកសារ PDF, JPG ឬ PNG ដែលមានទំហំរហូតដល់ ៥ MB។"],
  out_of_date: ["The case has changed. Check its latest status.", "សំណើបានផ្លាស់ប្តូរ។ សូមពិនិត្យស្ថានភាពថ្មី។"],
  forbidden: ["Your account cannot perform this action.", "គណនីរបស់អ្នកមិនមានសិទ្ធិធ្វើសកម្មភាពនេះទេ។"],
  not_found: ["That request could not be found.", "រកមិនឃើញសំណើនេះទេ។"],
  withdrawn: ["The parent withdrew this approval. No data can be requested.", "ឪពុកម្តាយបានដកការយល់ព្រម។"],
  already_released: ["The data for this case was already released once.", "ទិន្នន័យសម្រាប់សំណើនេះបានផ្តល់រួចហើយ។"],
  release_in_progress: ["The commune is retrieving data now, so this cannot be withdrawn.", "ឃុំកំពុងទទួលទិន្នន័យ មិនអាចដកបានទេ។"],
  review_needed: ["Review everything the parent sent first.", "សូមពិនិត្យព័ត៌មាន និងឯកសារជាមុនសិន។"],
  already_issued: ["A certificate already exists for this child.", "សំបុត្រកំណើតមានរួចហើយ។"],
  exchange_unavailable: ["The data exchange did not respond. Try again.", "ការផ្លាស់ប្តូរទិន្នន័យមិនឆ្លើយតប។"],
  reply_invalid: ["MOI's reply failed its signature check and was discarded.", "ចម្លើយពី MOI មិនត្រឹមត្រូវ ហើយត្រូវបានបោះចោល។"],
  moi_unavailable: ["MOI (CamDX sandbox) did not answer. Nothing was released. Try again.", "ក្រសួងមហាផ្ទៃ (CamDX) មិនឆ្លើយតប។ មិនមានទិន្នន័យត្រូវបានផ្តល់ទេ។"],
  moi_access_refused: ["The CamDX sandbox refused our team token. Nothing was released.", "CamDX បានបដិសេធសិទ្ធិរបស់ក្រុម។ មិនមានទិន្នន័យត្រូវបានផ្តល់ទេ។"],
  moi_not_configured: ["No CamDX sandbox token is set on this server. Add it to mvp/.env.", "មិនទាន់មានសិទ្ធិ CamDX នៅលើម៉ាស៊ីននេះទេ។"],
  token_already_used: ["Token already used.", "សិទ្ធិនេះបានប្រើរួចហើយ។"],
  token_expired: ["Token expired.", "សិទ្ធិនេះផុតកំណត់។"],
  token_invalid: ["Token signature is not valid.", "ហត្ថលេខាមិនត្រឹមត្រូវ។"],
};

const SHARED_FIELDS = [
  ["Hospital birth notice for each child", "លិខិតជូនដំណឹងកំណើតពីមន្ទីរពេទ្យ"],
  ["Parent identity and relationship to the child", "អត្តសញ្ញាណឪពុកម្តាយ និងទំនាក់ទំនងជាមួយកូន"],
  ["Parents' marriage record", "ព័ត៌មានអាពាហ៍ពិពាហ៍របស់ឪពុកម្តាយ"],
];

const MISSING_ITEMS = {
  marriage_certificate: ["Marriage certificate", "សំបុត្រអាពាហ៍ពិពាហ៍"],
};

/* Simulated push: [title, text]. No family data, because a real one shows on the lock screen. */
const PUSH = {
  rejected: [["Please check your request", "សូមពិនិត្យសំណើរបស់អ្នក"],
    ["A birth notice number could not be verified. Tap to fix it.", "លេខលិខិតជូនដំណឹងកំណើតមិនអាចផ្ទៀងផ្ទាត់បានទេ។ ចុចដើម្បីកែ។"]],
  missing: [["Action needed", "ត្រូវការសកម្មភាពពីអ្នក"],
    ["Your commune office needs something from you. Tap to see what.", "ឃុំ ឬសង្កាត់ត្រូវការព័ត៌មានពីអ្នក។ ចុចដើម្បីមើល។"]],
  ready: [["Ready to collect", "អាចមកទទួលបាន"],
    ["Your birth certificate is ready. Bring your ID to the commune office.", "សំបុត្រកំណើតរួចរាល់ហើយ។ សូមយកអត្តសញ្ញាណបណ្ណមកឃុំ ឬសង្កាត់។"]],
};

const SAMPLE_PIN = "246810";
const QR_SECONDS = 30;
