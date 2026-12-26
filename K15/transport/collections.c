/* Deux collections de l'interface HID n°1 du K15 pour le préfixe Wine dédié. */
#include <windows.h>
#define API __declspec(dllexport)
typedef struct {
  DWORD size;
  GUID id;
  DWORD flags;
  ULONG_PTR index;
} Interface;
API HANDLE WINAPI SetupDiGetClassDevsW(const GUID *id, LPCWSTR bus, HWND win,
                                       DWORD flags) {
  return (HANDLE)1;
}
API BOOL WINAPI SetupDiDestroyDeviceInfoList(HANDLE set) { return TRUE; }
API BOOL WINAPI SetupDiEnumDeviceInterfaces(HANDLE set, void *device,
                                            const GUID *id, DWORD index,
                                            Interface *out) {
  if (index >= 2) {
    SetLastError(ERROR_NO_MORE_ITEMS);
    return FALSE;
  }
  out->id = *id;
  out->index = index;
  out->flags = 1;
  return TRUE;
}
API BOOL WINAPI SetupDiGetDeviceInterfaceDetailW(HANDLE set, Interface *item,
                                                 void *detail, DWORD room,
                                                 DWORD *used, void *unused) {
  LPCWSTR name = item->index ? L"Z:\\test\\bus\\VID_258A&PID_0049_06"
                             : L"Z:\\test\\bus\\VID_258A&PID_0049_05";
  DWORD bytes = 4 + (lstrlenW(name) + 1) * sizeof(WCHAR);
  if (used)
    *used = bytes;
  if (!detail || room < bytes) {
    SetLastError(ERROR_INSUFFICIENT_BUFFER);
    return FALSE;
  }
  lstrcpyW((WCHAR *)((BYTE *)detail + 4), name);
  return TRUE;
}
BOOL WINAPI DllMain(HINSTANCE dll, DWORD reason, void *arg) { return TRUE; }
