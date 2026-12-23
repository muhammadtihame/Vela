#import <React/RCTBridgeModule.h>

@interface RCT_EXTERN_MODULE(VelaIntents, NSObject)
RCT_EXTERN_METHOD(openUrl:(NSString *)urlString resolver:(RCTPromiseResolveBlock)resolve rejecter:(RCTPromiseRejectBlock)reject)
RCT_EXTERN_METHOD(launchIntent:(NSString *)action data:(NSString *)data resolver:(RCTPromiseResolveBlock)resolve rejecter:(RCTPromiseRejectBlock)reject)
@end
