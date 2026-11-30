import type { LanguageCode } from '../types/api';

export interface UiStrings {
  tagline: string;
  startConversation: string;
  micPermissionNote: string;
  tapToSpeak: string;
  listening: string;
  processing: string;
  typeFallbackPlaceholder: string;
  send: string;
  demoStepLabel: string;
  reviewTitle: string;
  confirmTitle: string;
  simWarning: string;
  confirmBtn: string;
  editBtn: string;
  cancelBtn: string;
  executeBtn: string;
  downloadPdf: string;
  startNew: string;
  driverMode: string;
  fleetDashboard: string;
  demoSamples: Array<{ label: string; text: string }>;
}

export const UI_STRINGS: Record<LanguageCode, UiStrings> = {
  en: {
    tagline: 'Speak the breakdown. RaastaVaani structures, validates, and prepares the workflow.',
    startConversation: 'Start Breakdown Conversation',
    micPermissionNote:
      'Microphone access is used only while you tap Speak. Audio is never permanently stored. If your browser blocks voice, use Demo Mode or Manual Text below.',
    tapToSpeak: 'Tap to Speak',
    listening: 'Listening... speak clearly',
    processing: 'Processing...',
    typeFallbackPlaceholder: 'Or type your message here (manual fallback)...',
    send: 'Send',
    demoStepLabel: 'Demo Mode Quick Utterances (Simulated Speech)',
    reviewTitle: 'Extracted Breakdown Details',
    confirmTitle: 'Final Driver Confirmation Required',
    simWarning: 'SIMULATED OPERATION — NOT SUBMITTED TO GSTN. Confirming executes a local simulation and generates a PDF summary.',
    confirmBtn: 'Confirm All Details',
    editBtn: 'Edit Details',
    cancelBtn: 'Cancel Workflow',
    executeBtn: 'Run Simulated E-Way Bill Update',
    downloadPdf: 'Download Simulation PDF Report',
    startNew: 'Start New Breakdown Workflow',
    driverMode: 'Driver Voice Mode',
    fleetDashboard: 'Fleet Dashboard',
    demoSamples: [
      { label: '1. Report Breakdown', text: 'My truck TS09 AB 1234 broke down near Kamareddy toll plaza due to tyre puncture' },
      { label: '2. Replacement Truck', text: 'Replacement vehicle number is TS08 CD 5678' },
      { label: '3. E-Way Bill & Distance', text: 'E-Way Bill number is 123456789012 and remaining distance is 180 km' },
    ],
  },
  hi: {
    tagline: 'अपनी समस्या बोलें। RaastaVaani विवरण जांचकर सुरक्षित वर्कफ़्लो तैयार करता है।',
    startConversation: 'ब्रेकडाउन बातचीत शुरू करें',
    micPermissionNote:
      'माइक्रोफ़ोन का उपयोग केवल बोलने के समय किया जाता है। ऑडियो स्थायी रूप से सेव नहीं होता। यदि माइक उपलब्ध न हो, तो डेमो मोड या टेक्स्ट का उपयोग करें।',
    tapToSpeak: 'बोलने के लिए दबाएं',
    listening: 'सुन रहा हूँ... साफ़ बोलें',
    processing: 'प्रोसेस हो रहा है...',
    typeFallbackPlaceholder: 'या यहाँ टाइप करें (मैन्युअल विकल्प)...',
    send: 'भेजें',
    demoStepLabel: 'डेमो मोड त्वरित वाक्य (सिमुलेटेड स्पीच)',
    reviewTitle: 'प्राप्त ब्रेकडाउन विवरण',
    confirmTitle: 'अंतिम ड्राइवर पुष्टि आवश्यक',
    simWarning: 'सिमुलेटेड कार्यवाही — GSTN को सबमिट नहीं किया जाएगा। पुष्टि करने पर लोकल सिमुलेशन और PDF रिपोर्ट बनेगी।',
    confirmBtn: 'सभी विवरण की पुष्टि करें',
    editBtn: 'विवरण बदलें',
    cancelBtn: 'वर्कफ़्लो रद्द करें',
    executeBtn: 'सिमुलेटेड ई-वे बिल अपडेट चलाएं',
    downloadPdf: 'सिमुलेशन PDF रिपोर्ट डाउनलोड करें',
    startNew: 'नया ब्रेकडाउन वर्कफ़्लो शुरू करें',
    driverMode: 'ड्राइवर वॉइस मोड',
    fleetDashboard: 'फ्लीट डैशबोर्ड',
    demoSamples: [
      { label: '1. ब्रेकडाउन बताएं', text: 'मेरी गाड़ी TS09 AB 1234 कामारेड्डी टोल के पास खराब हो गई है, टायर पंचर हो गया है' },
      { label: '2. दूसरी गाड़ी', text: 'दूसरी गाड़ी का नंबर TS08 CD 5678 है' },
      { label: '3. ई-वे बिल व दूरी', text: 'ई-वे बिल नंबर 123456789012 है और बाकी दूरी 180 किमी है' },
    ],
  },
  te: {
    tagline: 'మీ సమస్యను మాట్లాడండి. RaastaVaani వివరాలను తనిఖీ చేసి వర్క్‌ఫ్లో సిద్ధం చేస్తుంది.',
    startConversation: 'బ్రేక్‌డౌన్ సంభాషణ ప్రారంభించండి',
    micPermissionNote:
      'మైక్రోఫోన్ మీరు మాట్లాడేటప్పుడు మాత్రమే ఉపయోగించబడుతుంది. ఆడియో శాశ్వతంగా సేవ్ చేయబడదు. మైక్ లేకపోతే డెమో మోడ్ లేదా టెక్స్ట్ వాడండి.',
    tapToSpeak: 'మాట్లాడటానికి నొక్కండి',
    listening: 'వింటున్నాను... స్పష్టంగా మాట్లాడండి',
    processing: 'ప్రాసెస్ అవుతోంది...',
    typeFallbackPlaceholder: 'లేదా ఇక్కడ టైప్ చేయండి (మాన్యువల్ ఎంపిక)...',
    send: 'పంపండి',
    demoStepLabel: 'డెమో మోడ్ నమూనా వాక్యాలు (సిమ్యులేటెడ్ స్పీచ్)',
    reviewTitle: 'సేకరించిన బ్రేక్‌డౌన్ వివరాలు',
    confirmTitle: 'డ్రైవర్ తుది నిర్ధారణ అవసరం',
    simWarning: 'సిమ్యులేటెడ్ ప్రక్రియ — GSTN కు సమర్పించబడదు. నిర్ధారించిన తర్వాత లోకల్ సిమ్యులేషన్ మరియు PDF నివేదిక వస్తుంది.',
    confirmBtn: 'అన్ని వివరాలను నిర్ధారించండి',
    editBtn: 'వివరాలు మార్చండి',
    cancelBtn: 'వర్క్‌ఫ్లో రద్దు చేయండి',
    executeBtn: 'సిమ్యులేటెడ్ ఈ-వే బిల్ అప్‌డేట్ నడపండి',
    downloadPdf: 'సిమ్యులేషన్ PDF నివేదిక డౌన్‌లోడ్ చేయండి',
    startNew: 'కొత్త బ్రేక్‌డౌన్ వర్క్‌ఫ్లో ప్రారంభించండి',
    driverMode: 'డ్రైవర్ వాయిస్ మోడ్',
    fleetDashboard: 'ఫ్లీట్ డ్యాష్‌బోర్డ్',
    demoSamples: [
      { label: '1. బ్రేక్‌డౌన్ చెప్పండి', text: 'నా లారీ TS09 AB 1234 కామారెడ్డి టోల్ ప్లాజా దగ్గర పాడైపోయింది, టైర్ పంక్చర్ అయింది' },
      { label: '2. కొత్త వాహనం', text: 'కొత్త వాహనం నంబర్ TS08 CD 5678' },
      { label: '3. ఈ-వే బిల్ & దూరం', text: 'ఈ-వే బిల్ నంబర్ 123456789012, మిగిలిన దూరం 180 కిమీ' },
    ],
  },
};

export const SPEECH_LANG_MAP: Record<LanguageCode, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
};
