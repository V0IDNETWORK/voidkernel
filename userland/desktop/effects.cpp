#include <QWindow>
#include <QRegion>
#include <KWindowEffects>
extern "C" void void_enable_blur(void *window, int enabled)
{ if (window) KWindowEffects::enableBlurBehind(static_cast<QWindow *>(window), enabled != 0, QRegion()); }
extern "C" int void_blur_available(void)
{ return KWindowEffects::isEffectAvailable(KWindowEffects::BlurBehind) ? 1 : 0; }
