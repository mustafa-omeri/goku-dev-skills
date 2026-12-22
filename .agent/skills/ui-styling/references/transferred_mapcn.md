# mapcn — MapLibre GL + shadcn/ui Harita Desenleri (`transferred_mapcn.md`)

> Kaynak: [`AnmolSaini16/mapcn`](https://github.com/AnmolSaini16/mapcn) (MIT, aktif `2026-12-20`, Next 16 / React 19 / Tailwind v4 / shadcn v4 / MapLibre GL v6).
> **Kapsam:** Sıfır runtime bağımlılığı; bu dosya yalnızca harita/coğrafi görselleştirme görevi geldiğinde okunur.

## 1. Kurulum (Elle Yapıştırma Yasak)
`src/registry/map.tsx` ~2.927 satır tek dosyadır; **asla elle yazma/yapıştırma**. Önce `components.json` kontrol et, ardından shadcn CLI ile kur:

```bash
npx shadcn@latest add @mapcn/map
# Hazır bloklar (Next.js App Router yoluna iner; Vite/React Router'da src/pages/ altına taşı):
npx shadcn@latest add @mapcn/<block>
```

Bloklar (10): `analytics-map`, `choropleth`, `analytics-card`, `realtime-visitors`, `delivery-tracker`, `uptime-monitor`, `heatmap`, `community-globe`, `logistics-network`, `store-locator`.

## 2. Bileşen Anatomisi (`@/components/ui/map`)
```text
Map (useMap -> { map, isLoaded, resolvedTheme })
├── MapMarker (MarkerContent -> MarkerLabel, MarkerPopup, MarkerTooltip)
├── MapPopup
├── MapRoute (RouteProgress, RouteMarker)   # Sadece çizer; yön verisi parent'tan ([lng, lat][]) gelir
├── MapArc
├── MapGeoJSON                              # <Map blank> ile choropleth
├── MapDots                                 # GeoJSON poligonlarını nokta ızgarasıyla doldurur
├── MapClusterLayer                         # GPU kümeleme (yüzlerce+ nokta için zorunlu)
└── MapControls                             # showZoom, showCompass, showLocate, showFullscreen
```

## 3. Zorunlu Teknik Kurallar & Tuzaklar
1. **Koordinat sırası `[lng, lat]`:** Google/Leaflet'in tersidir. En sık yapılan hata.
2. **Sabit ebeveyn yüksekliği (Zero-CLS):** `<Map>` kapsayıcısına explicit yükseklik (`h-[400px]`, `min-h-[320px]`) ver; yoksa 0px boş görünür.
3. **WebGL CSS değişkeni körlüğü:** `MapRoute`, `MapArc`, `MapGeoJSON`, `MapDots`, `MapClusterLayer` WebGL canvas'ta çizilir; `var(--primary)` veya Tailwind sınıfı **çalışmaz**. `useMap().resolvedTheme` ile somut `#hex` / `rgb()` değer geçir.
4. **Tema senkronizasyonu:** `MutationObserver` (`class="dark"` ve `data-theme`) + sistem tercihi izlenir; inline stil objelerini memoize et (gereksiz `setStyle` reload'unu önler).
5. **Client sınırı & Dinamik Import:** `map.tsx` `"use client"` bileşenidir; veri çekme server component'te kalır.
6. **Büyük veri eşiği:** Yüzlerce+ noktada DOM `MapMarker` yerine GPU `MapClusterLayer` veya `MapGeoJSON` kullan; veriyi `useMemo` ile sabitle.
7. **WebGL2 Yokluğu & Error Boundary:** WebGL2 yoksa `GPUInitializationError` fırlar; `<Map>` bileşenini Error Boundary + tablo/liste fallback'iyle sar (`charts.csv` satır 6).
8. **W4 Zero-CLS Skeleton Kabuğu:** `mapcn`'in `DefaultLoader` bileşeni 3 noktalı pulse ve `MapControls` geolocation `Loader2` spin kullanır. Harita yüklenirken dış kart kabuğunu geometry-matched `.skeleton` kasetiyle sar.

## 4. Lisans, Kota & CSP
- **CARTO varsayılan basemap:** Ticari **1M tile/ay** (ticari dışı 5M/ay) ücretsiz; **CARTO ve OpenStreetMap atıfını asla gizleme**. Ücretsiz/limitsiz alternatif:
  ```tsx
  styles={{
    light: "https://tiles.openfreemap.org/styles/positron",
    dark: "https://tiles.openfreemap.org/styles/dark",
  }}
  ```
- **Sıkı CSP / Worker:** Varsayılan worker `unpkg.com` üzerinden yüklenir. CSP için `script-src 'self' https://unpkg.com; worker-src 'self' blob:;` izin ver veya `maplibre-gl-worker.mjs` + `maplibre-gl-shared.mjs` dosyalarını `public/` altına self-host et.
- **Basemap seçimi:** Sokak/adres/takip → `<Map>`; choropleth/dot-globe/arc (veri = harita) → `<Map blank>`.

## 5. Router Uyarlaması (Next Dışı)
- **Vite / React Router / TanStack Router:** `app/<route>/page.tsx` çıktısını `src/pages/<route>/` altına taşı, relative import'ları düzelt, yalnız boş `app/<route>/` klasörünü sil.
