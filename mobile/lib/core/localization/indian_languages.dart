/// All 22 Scheduled Indian Languages (Eighth Schedule) + English.
/// Explicitly separates offline on-device speech support from online speech services.
class IndianLanguagePack {
  const IndianLanguagePack({
    required this.code,
    required this.englishName,
    required this.nativeName,
    required this.offlineTextPackAvailable,
    required this.offlineSttSupported,
    required this.offlineTtsSupported,
    required this.packSizeMb,
    required this.localUnits,
  });

  final String code;
  final String englishName;
  final String nativeName;
  final bool offlineTextPackAvailable;
  final bool offlineSttSupported;
  final bool offlineTtsSupported;
  final double packSizeMb;
  final List<String> localUnits;

  String get speechCapabilityLabel {
    if (offlineSttSupported && offlineTtsSupported) {
      return 'Offline Voice & Text Pack Ready';
    }
    if (offlineTtsSupported) {
      return 'Offline Readout Ready (Voice Input requires internet)';
    }
    return 'Offline Text & Icons (Voice requires internet)';
  }
}

const List<IndianLanguagePack> scheduledIndianLanguages = [
  IndianLanguagePack(code: 'te', englishName: 'Telugu', nativeName: 'తెలుగు', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 17.8, localUnits: ['Ekaram', 'Gunta', 'Quintal']),
  IndianLanguagePack(code: 'hi', englishName: 'Hindi', nativeName: 'हिन्दी', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 18.5, localUnits: ['Bigha', 'Acre', 'Quintal']),
  IndianLanguagePack(code: 'en', englishName: 'English', nativeName: 'English', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 14.2, localUnits: ['Acre', 'Hectare', 'Kg', 'Quintal']),
  IndianLanguagePack(code: 'ta', englishName: 'Tamil', nativeName: 'தமிழ்', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 17.4, localUnits: ['Acre', 'Cent', 'Quintal']),
  IndianLanguagePack(code: 'kn', englishName: 'Kannada', nativeName: 'ಕನ್ನಡ', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 17.1, localUnits: ['Acre', 'Gunta', 'Quintal']),
  IndianLanguagePack(code: 'ml', englishName: 'Malayalam', nativeName: 'മലയാളം', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 16.9, localUnits: ['Acre', 'Cent', 'Kg']),
  IndianLanguagePack(code: 'mr', englishName: 'Marathi', nativeName: 'मराठी', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 16.5, localUnits: ['Acre', 'Guntha', 'Quintal']),
  IndianLanguagePack(code: 'bn', englishName: 'Bengali', nativeName: 'বাংলা', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 17.6, localUnits: ['Bigha', 'Katha', 'Maund']),
  IndianLanguagePack(code: 'gu', englishName: 'Gujarati', nativeName: 'ગુજરાતી', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 16.2, localUnits: ['Vighu', 'Acre', 'Maund']),
  IndianLanguagePack(code: 'pa', englishName: 'Punjabi', nativeName: 'ਪੰਜਾਬੀ', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 15.8, localUnits: ['Killa', 'Kanal', 'Quintal']),
  IndianLanguagePack(code: 'or', englishName: 'Odia', nativeName: 'ଓଡ଼ିଆ', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: true, packSizeMb: 12.0, localUnits: ['Acre', 'Guntha', 'Quintal']),
  IndianLanguagePack(code: 'as', englishName: 'Assamese', nativeName: 'অসমীয়া', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: true, packSizeMb: 11.4, localUnits: ['Bigha', 'Katha', 'Lecha']),
  IndianLanguagePack(code: 'ur', englishName: 'Urdu', nativeName: 'اردو', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 15.3, localUnits: ['Acre', 'Bigha', 'Quintal']),
  IndianLanguagePack(code: 'sa', englishName: 'Sanskrit', nativeName: 'संस्कृतम्', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 6.2, localUnits: ['Acre', 'Hectare', 'Kg']),
  IndianLanguagePack(code: 'ks', englishName: 'Kashmiri', nativeName: 'कॉशुर / کٲشُر', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 5.8, localUnits: ['Kanal', 'Marla', 'Quintal']),
  IndianLanguagePack(code: 'kok', englishName: 'Konkani', nativeName: 'कोंकणी', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 6.1, localUnits: ['Acre', 'Guntha', 'Quintal']),
  IndianLanguagePack(code: 'mni', englishName: 'Manipuri', nativeName: 'মৈতৈলোন্', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 5.5, localUnits: ['Sangam', 'Pari', 'Kg']),
  IndianLanguagePack(code: 'ne', englishName: 'Nepali', nativeName: 'नेपाली', offlineTextPackAvailable: true, offlineSttSupported: true, offlineTtsSupported: true, packSizeMb: 13.4, localUnits: ['Ropani', 'Aana', 'Bigha']),
  IndianLanguagePack(code: 'brx', englishName: 'Bodo', nativeName: 'बड़ो', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 5.1, localUnits: ['Bigha', 'Katha', 'Quintal']),
  IndianLanguagePack(code: 'doi', englishName: 'Dogri', nativeName: 'डोगरी', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 5.2, localUnits: ['Kanal', 'Marla', 'Quintal']),
  IndianLanguagePack(code: 'sat', englishName: 'Santali', nativeName: 'ᱥᱟᱱᱛᱟᱲᱤ', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 4.9, localUnits: ['Bigha', 'Acre', 'Kg']),
  IndianLanguagePack(code: 'mai', englishName: 'Maithili', nativeName: 'मैथिली', offlineTextPackAvailable: true, offlineSttSupported: false, offlineTtsSupported: false, packSizeMb: 5.6, localUnits: ['Bigha', 'Katha', 'Dhur']),
];
