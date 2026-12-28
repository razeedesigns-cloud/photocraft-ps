// Ventana de carga de PhotoCraft PS. photocraft.exe la abre al arrancar y le escribe por la entrada
// estandar, una linea por paso; cuando la entrada se cierra (el programa ya se ve, o termino) se va.
#define UNICODE
#define NOMINMAX
#include <windows.h>
#include <objidl.h>
#include <algorithm>
#include <memory>
#include <string>
using std::max; using std::min;
#include <gdiplus.h>
#include <shlwapi.h>
using namespace Gdiplus;

static const int ANCHO = 750, ALTO = 500;
static const ULONGLONG MINIMO = 1600, MAXIMO = 60000, SALIDA = 160;
static HWND ventana;
static Bitmap *lienzo, *fondo;
static PrivateFontCollection *letras;
static double escala = 1;
static std::wstring paso;
static ULONGLONG inicio, fin;
static bool listo;

static std::pair<void*, DWORD> recurso(int id) {
    HRSRC r = FindResourceW(nullptr, MAKEINTRESOURCEW(id), RT_RCDATA);
    return {LockResource(LoadResource(nullptr, r)), SizeofResource(nullptr, r)};
}

static void pintar(BYTE alfa) {
    int w = lienzo->GetWidth(), h = lienzo->GetHeight();
    Bitmap cuadro(w, h, PixelFormat32bppPARGB);
    {
        Graphics g(&cuadro);
        g.DrawImage(lienzo, 0, 0, w, h);
        g.SetTextRenderingHint(TextRenderingHintAntiAlias);
        FontFamily f; int n = 0;
        letras->GetFamilies(1, &f, &n);
        Font fuente(n ? &f : FontFamily::GenericSansSerif(), REAL(12 * escala), FontStyleRegular, UnitPixel);
        SolidBrush tinta(Color(255, 200, 200, 200));
        StringFormat formato(StringFormat::GenericTypographic());
        formato.SetTrimming(StringTrimmingEllipsisCharacter);
        formato.SetFormatFlags(formato.GetFormatFlags() | StringFormatFlagsNoWrap);
        g.DrawString(paso.c_str(), -1, &fuente, RectF(REAL(32 * escala), REAL(228 * escala), REAL(270 * escala), REAL(18 * escala)), &formato, &tinta);
    }
    HBITMAP mapa = nullptr;
    cuadro.GetHBITMAP(Color(0, 0, 0, 0), &mapa);
    HDC pantalla = GetDC(nullptr), memoria = CreateCompatibleDC(pantalla);
    HGDIOBJ antes = SelectObject(memoria, mapa);
    SIZE tam{w, h}; POINT cero{0, 0};
    BLENDFUNCTION mezcla{AC_SRC_OVER, 0, alfa, AC_SRC_ALPHA};
    UpdateLayeredWindow(ventana, pantalla, nullptr, &tam, memoria, &cero, 0, &mezcla, ULW_ALPHA);
    SelectObject(memoria, antes); DeleteObject(mapa); DeleteDC(memoria); ReleaseDC(nullptr, pantalla);
}

static LRESULT CALLBACK proceso(HWND h, UINT m, WPARAM w, LPARAM l) {
    switch (m) {
    case WM_APP: {
        std::unique_ptr<std::wstring> t(reinterpret_cast<std::wstring*>(l));
        paso = *t;
        if (!fin) pintar(255);
        return 0;
    }
    case WM_APP + 1: listo = true; return 0;
    case WM_LBUTTONDOWN: if (!fin) fin = GetTickCount64(); return 0;
    case WM_MOUSEACTIVATE: return MA_NOACTIVATE;
    case WM_TIMER: {
        ULONGLONG ahora = GetTickCount64();
        if (!fin && ((listo && ahora - inicio >= MINIMO) || ahora - inicio >= MAXIMO)) fin = ahora;
        if (fin) {
            ULONGLONG va = ahora - fin;
            if (va >= SALIDA) DestroyWindow(h);
            else pintar(BYTE(255 - 255 * va / SALIDA));
        }
        return 0;
    }
    case WM_DESTROY: PostQuitMessage(0); return 0;
    }
    return DefWindowProcW(h, m, w, l);
}

static DWORD WINAPI leer(void*) {
    HANDLE entrada = GetStdHandle(STD_INPUT_HANDLE);
    std::string linea; char c; DWORD n;
    while (entrada && entrada != INVALID_HANDLE_VALUE && ReadFile(entrada, &c, 1, &n, nullptr) && n) {
        if (c != '\n') { if (linea.size() < 200) linea += c; continue; }
        int k = MultiByteToWideChar(CP_UTF8, 0, linea.data(), int(linea.size()), nullptr, 0);
        auto t = new std::wstring(k, L' ');
        MultiByteToWideChar(CP_UTF8, 0, linea.data(), int(linea.size()), &(*t)[0], k);
        if (!PostMessageW(ventana, WM_APP, 0, LPARAM(t))) delete t;
        linea.clear();
    }
    PostMessageW(ventana, WM_APP + 1, 0, 0);
    return 0;
}

int WINAPI wWinMain(HINSTANCE yo, HINSTANCE, PWSTR, int) {
    SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
    ULONG_PTR gdi; GdiplusStartupInput entrada; GdiplusStartup(&gdi, &entrada, nullptr);
    POINT raton; GetCursorPos(&raton);
    HMONITOR monitor = MonitorFromPoint(raton, MONITOR_DEFAULTTOPRIMARY);
    MONITORINFO info{sizeof info}; GetMonitorInfoW(monitor, &info);

    WNDCLASSW clase{}; clase.lpfnWndProc = proceso; clase.hInstance = yo; clase.lpszClassName = L"PhotoCraftPSCarga"; clase.hCursor = LoadCursorW(nullptr, IDC_APPSTARTING);
    RegisterClassW(&clase);
    ventana = CreateWindowExW(WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_TOPMOST | WS_EX_NOACTIVATE, clase.lpszClassName, L"PhotoCraft PS", WS_POPUP,
                              info.rcWork.left, info.rcWork.top, 10, 10, nullptr, nullptr, yo, nullptr);
    escala = GetDpiForWindow(ventana) / 96.0;
    int w = int(ANCHO * escala + .5), h = int(ALTO * escala + .5);

    auto png = recurso(escala > 1 ? 2 : 1);
    IStream *flujo = SHCreateMemStream(static_cast<BYTE*>(png.first), png.second);
    fondo = new Bitmap(flujo);
    lienzo = new Bitmap(w, h, PixelFormat32bppPARGB);
    { Graphics g(lienzo); g.SetInterpolationMode(InterpolationModeHighQualityBicubic); g.SetPixelOffsetMode(PixelOffsetModeHalf); g.DrawImage(fondo, Rect(0, 0, w, h)); }
    auto ttf = recurso(3);
    letras = new PrivateFontCollection; letras->AddMemoryFont(ttf.first, int(ttf.second));

    SetWindowPos(ventana, nullptr, (info.rcMonitor.left + info.rcMonitor.right - w) / 2, (info.rcMonitor.top + info.rcMonitor.bottom - h) / 2, w, h, SWP_NOACTIVATE | SWP_NOZORDER);
    inicio = GetTickCount64();
    pintar(255);
    ShowWindow(ventana, SW_SHOWNOACTIVATE);
    SetTimer(ventana, 1, 15, nullptr);
    CloseHandle(CreateThread(nullptr, 0, leer, nullptr, 0, nullptr));
    MSG m;
    while (GetMessageW(&m, nullptr, 0, 0) > 0) DispatchMessageW(&m);
    ExitProcess(0);  // el hilo que lee puede seguir esperando
}
