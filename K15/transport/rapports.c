/* Transport des rapports de fonctionnalités du K15 vers le processus Linux.
   Aucun accès aux entrées du clavier ni à /dev depuis Wine. */
#include <windows.h>
#define API __declspec(dllexport)
#define BUS "Z:\\test\\bus\\"
API void WINAPI HidD_GetHidGuid(GUID *id) {
  static const GUID hid = {
      0x4d1e55b2, 0xf16f, 0x11cf, {0x88, 0xcb, 0, 0x11, 0x11, 0, 0, 0x30}};
  *id = hid;
}
API BOOLEAN WINAPI HidD_GetPreparsedData(HANDLE h, void **p) {
  *p = (void *)(ULONG_PTR)GetFileSize(h, NULL);
  return *p == (void *)5 || *p == (void *)6;
}
API BOOLEAN WINAPI HidD_FreePreparsedData(void *p) { return TRUE; }
API BOOLEAN WINAPI HidD_GetAttributes(HANDLE h, WORD *attr) {
  attr[0] = 12;
  attr[1] = 0;
  attr[2] = 0x258a;
  attr[3] = 0x0049;
  attr[4] = 0x0103;
  return TRUE;
}
API BOOLEAN WINAPI HidD_GetProductString(HANDLE h, WCHAR *s, ULONG n) {
  if (n < 32)
    return FALSE;
  lstrcpyW(s, L"Gaming Keyboard");
  return TRUE;
}
API LONG WINAPI HidP_GetCaps(void *p, WORD *c) {
  for (int i = 0; i < 32; i++)
    c[i] = 0;
  c[0] = 1;
  c[1] = 0xff00;
  c[4] = p == (void *)5 ? 6 : 1032;
  c[30] = 1;
  c[31] = 1;
  return 0x110000;
}
API LONG WINAPI HidP_GetSpecificValueCaps(int type, WORD page, WORD link,
                                          WORD usage, BYTE *c, DWORD *n,
                                          void *p) {
  if (!*n)
    return 0;
  *n = 1;
  c[2] = (BYTE)(ULONG_PTR)p;
  return 0x110000;
}
API LONG WINAPI HidP_GetSpecificButtonCaps(int type, WORD page, WORD link,
                                           WORD usage, BYTE *c, DWORD *n,
                                           void *p) {
  *n = 0;
  return 0;
}
static BOOLEAN transfer(BYTE *buf, DWORD size, BOOL get) {
  if (!buf || size > 1032 || size < 2)
    return FALSE;
  DWORD sent = 0, got = 0;
  HANDLE h = CreateFileA(BUS "envoi.tmp", GENERIC_WRITE, 0, NULL, CREATE_ALWAYS,
                         0, NULL);
  if (h == INVALID_HANDLE_VALUE)
    return FALSE;
  DWORD n = get ? 1 : size;
  BOOL good = WriteFile(h, buf, n, &sent, NULL);
  CloseHandle(h);
  if (!good || sent != n || !MoveFileA(BUS "envoi.tmp", BUS "envoi"))
    return FALSE;
  for (int i = 0; i < 500; i++) {
    h = CreateFileA(BUS "retour", GENERIC_READ, 0, NULL, OPEN_EXISTING, 0,
                    NULL);
    if (h != INVALID_HANDLE_VALUE) {
      BYTE ack = 0;
      good = ReadFile(h, get ? buf : &ack, get ? size : 1, &got, NULL);
      CloseHandle(h);
      DeleteFileA(BUS "retour");
      return good && got > 0 && (get || ack == 1);
    }
    Sleep(5);
  }
  return FALSE;
}
API BOOLEAN WINAPI HidD_SetFeature(HANDLE h, BYTE *buf, ULONG n) {
  return transfer(buf, n, FALSE);
}
API BOOLEAN WINAPI HidD_GetFeature(HANDLE h, BYTE *buf, ULONG n) {
  return transfer(buf, n, TRUE);
}
BOOL WINAPI DllMain(HINSTANCE dll, DWORD reason, void *arg) { return TRUE; }
