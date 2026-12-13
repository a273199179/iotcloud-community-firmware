#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace daikin {

// The first 32 bytes preserve the board descriptor accepted by v0.9 firmware.
// This entire record is part of the signed application payload. Read it only at
// this fixed offset; finding one of these strings elsewhere is not an identity.
struct FirmwareIdentity {
  char target[32];
  char variant[32];
#ifdef PHICOMM_MIOT_BLE
  // Existing full and Mi Home builds check the first 64 bytes. Append the
  // edition so both can install the first protected Mi Home update.
  char edition[16];
#endif
};
#ifdef PHICOMM_MIOT_BLE
static_assert(offsetof(FirmwareIdentity,edition)==64,"Unexpected Mi Home identity layout");
#else
static_assert(sizeof(FirmwareIdentity)==64,"Unexpected firmware identity layout");
#endif
static constexpr size_t firmwareDescriptorOffset=32;
static constexpr size_t firmwareProjectOffset=firmwareDescriptorOffset+48;
static constexpr size_t firmwareIdentityOffset=firmwareDescriptorOffset+256;
static constexpr size_t firmwarePrefixSize=firmwareIdentityOffset+sizeof(FirmwareIdentity);

// A manual upload selects the edition. Pin the uploaded identity for readback,
// keeping the hardware target fixed and allowing Hub only on G2.
static inline bool selectUploadIdentity(const uint8_t *image,size_t length,
                                        const FirmwareIdentity &current,
                                        FirmwareIdentity &expected){
  if(length<firmwarePrefixSize)return false;
  memcpy(&expected,image+firmwareIdentityOffset,sizeof(expected));
  if(memcmp(expected.target,current.target,sizeof(current.target)))return false;
  static const char full[32]="PHICOMM-DAIKIN-1:full",hub[32]="PHICOMM-DAIKIN-1:hub";
  // Mi Home and legacy full images share the same base descriptor.
  return !memcmp(expected.variant,full,sizeof(full))||
         (!strcmp(current.target,"BRY88AB151K")&&!memcmp(expected.variant,hub,sizeof(hub)));
}

// The dedicated conversion endpoint always requires a signed Hub image.
static inline bool fullToHubIdentity(const FirmwareIdentity &current,
                                     FirmwareIdentity &expected){
  static const char full[32]="PHICOMM-DAIKIN-1:full",hub[32]="PHICOMM-DAIKIN-1:hub";
  if(memcmp(current.variant,full,sizeof(full)))return false;
  expected=current;
  memcpy(expected.variant,hub,sizeof(hub));
  return true;
}

// This checks identity, not authenticity. Signed uploads must also complete the
// trusted-key signature and staged-payload digest checks before activation.
static inline bool matchingFirmwarePrefix(const uint8_t *image,size_t length,
                                         const FirmwareIdentity &expected,
                                         const char project[32]){
  static const uint8_t descriptorMagic[]={0x32,0x54,0xcd,0xab};
  return image&&project&&length>=firmwarePrefixSize&&image[0]==0xe9&&
    !memcmp(image+firmwareDescriptorOffset,descriptorMagic,sizeof(descriptorMagic))&&
    !memcmp(image+firmwareProjectOffset,project,32)&&
    !memcmp(image+firmwareIdentityOffset,&expected,sizeof(expected));
}

} // namespace daikin
