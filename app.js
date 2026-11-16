(function () {
  "use strict";

  const itemsById = Object.fromEntries(DATA.items.map((i) => [i.id, i]));
  let minLocalWeight = 1;
  let showAesthetic = true;
  let showSubculture = true;
  let searchQuery = "";

  const maxLocal = Math.max(1, ...DATA.markers.map((m) => m.localWeight));
  const sliderMax = Math.min(10, maxLocal);

  const COLORS = {
    darkBlue: "#1A0089",
    green: "#B7CF4F",
    orange: "#FF5E33",
    cream: "#EFE7D3",
  };

  document.getElementById("source-label").textContent =
    `${DATA.meta.source} · ${DATA.meta.totalRespondents} респондентов`;

  const slider = document.getElementById("weight-slider");
  slider.max = String(sliderMax);
  document.getElementById("weight-value").textContent = "1";

  const map = L.map("map", { zoomControl: false }).setView([55.75, 37.62], 10);
  L.control.zoom({ position: "bottomright" }).addTo(map);


L.tileLayer(
  "https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png?key=https://basemaps.cartocdn.com/gl/voyager-gl-style/style.json?key=cb1_5a69_1_aa6a4aff8bdab77b197177a2",
  {
    attribution:
      '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors · &copy; <a href="https://carto.com/">CARTO</a>',
    maxZoom: 19,
    subdomains: "abcd",
  }
).addTo(map);


  const clusterGroup = L.markerClusterGroup({
    maxClusterRadius: 50,
    spiderfyOnMaxZoom: true,
    showCoverageOnHover: false,
    iconCreateFunction(cluster) {
      const n = cluster.getChildCount();
      const size = Math.min(56, 30 + Math.log(n + 1) * 9);
      return L.divIcon({
        html: `<div class="cluster-icon">${n}</div>`,
        className: "cluster-wrap",
        iconSize: [size, size],
      });
    },
  });
  map.addLayer(clusterGroup);

  const districtLayers = {};

  function logSize(localWeight) {
    const t =
      (Math.log(localWeight + 1) - Math.log(2)) /
      (Math.log(maxLocal + 1) - Math.log(2) || 1);
    return Math.round(22 + Math.max(0, Math.min(1, t)) * 58);
  }

  function iconPath(itemId) {
    const file = DATA.iconMap && DATA.iconMap[itemId];
    return file ? `icons/${file}` : null;
  }

  function markerHtml(item, size) {
    const cat = item.category === "aesthetic" ? "aesthetic" : "subculture";
    const src = iconPath(item.id);
    if (src) {
      const safeName = item.name.replace(/"/g, "&quot;");
      return (
        `<div class="map-marker map-marker--${cat} map-marker--has-img" ` +
        `style="width:${size}px;height:${size}px">` +
        `<img src="${src}" alt="${safeName}" class="map-marker__img" loading="lazy" />` +
        `</div>`
      );
    }
    const abbr = item.name
      .replace(/core/gi, "")
      .trim()
      .split(/\s+/)
      .map((w) => w[0])
      .join("")
      .slice(0, 3)
      .toUpperCase();
    return `<div class="map-marker map-marker--${cat}" style="width:${size}px;height:${size}px">${abbr}</div>`;
  }

  function passesFilter(marker) {
    const item = itemsById[marker.itemId];
    if (!item) return false;
    if (item.category === "aesthetic" && !showAesthetic) return false;
    if (item.category === "subculture" && !showSubculture) return false;
    if (marker.localWeight < minLocalWeight) return false;
    if (searchQuery && !item.name.toLowerCase().includes(searchQuery)) return false;
    return true;
  }

  function setModalTheme(item) {
    const panel = document.getElementById("modal-panel");
    panel.classList.remove("swatch-card--aesthetic", "swatch-card--subculture");
    panel.classList.add(
      item.category === "aesthetic" ? "swatch-card--aesthetic" : "swatch-card--subculture"
    );
  }

  function openModal(marker) {
    const item = itemsById[marker.itemId];
    if (!item) return;
    setModalTheme(item);
    document.getElementById("modal-category").textContent =
      item.category === "aesthetic" ? "Эстетика" : "Субкультура";
    document.getElementById("modal-title").textContent = item.name;
    document.getElementById("modal-weight").textContent = String(item.weight);
    document.getElementById("modal-district").textContent = marker.district;
    document.getElementById("modal-local").textContent = String(marker.localWeight);
    document.getElementById("modal-desc").textContent = item.description;
    const ul = document.getElementById("modal-districts");
    ul.innerHTML = "";
    item.districts.forEach((d) => {
      const li = document.createElement("li");
      li.textContent = d;
      ul.appendChild(li);
    });
    document.getElementById("modal").hidden = false;
  }

  function closeModal() {
    document.getElementById("modal").hidden = true;
  }

  function showDistrictPanel(district) {
    const panel = document.getElementById("district-panel");
    const list = document.getElementById("district-panel-list");
    const dInfo = DATA.districts[district];
    const aes = dInfo?.aestheticsCount ?? 0;
    const sub = dInfo?.subculturesCount ?? 0;
    document.getElementById("district-panel-title").textContent =
      `${district}: ${aes} эстетик, ${sub} субкультур`;
    const entries = DATA.markers
      .filter((m) => m.district === district)
      .map((m) => ({ ...m, item: itemsById[m.itemId] }))
      .filter((e) => e.item && passesFilter(e))
      .sort((a, b) => b.localWeight - a.localWeight);

    list.innerHTML = "";
    if (!entries.length) {
      const li = document.createElement("li");
      li.textContent = "Нет данных по фильтрам";
      list.appendChild(li);
    } else {
      entries.forEach(({ item, localWeight }) => {
        const li = document.createElement("li");
        li.innerHTML = `<span>${item.name}</span><span>${localWeight}</span>`;
        list.appendChild(li);
      });
    }
    panel.hidden = false;
  }

  function hideDistrictPanel() {
    document.getElementById("district-panel").hidden = true;
  }

  function buildMarkers() {
    clusterGroup.clearLayers();

    DATA.markers.forEach((m) => {
      if (!passesFilter(m)) return;
      const item = itemsById[m.itemId];
      const size = logSize(m.localWeight);
      const icon = L.divIcon({
        html: markerHtml(item, size),
        className: "",
        iconSize: [size, size],
        iconAnchor: [size / 2, size / 2],
      });
      const leafletMarker = L.marker([m.lat, m.lng], { icon });
      leafletMarker.bindTooltip(
        `<span>${item.name}</span><span class="map-tooltip__meta">${m.district} · ${m.localWeight}</span>`,
        {
          direction: "top",
          offset: [0, -size / 2 - 4],
          className: "map-tooltip",
        }
      );
      leafletMarker.on("click", () => openModal(m));
      clusterGroup.addLayer(leafletMarker);
    });
  }

  function districtBadgeHtml(d) {
    const aes = d.aestheticsCount ?? 0;
    const sub = d.subculturesCount ?? 0;
    return (
      `<div class="district-badge">` +
      `<div class="district-badge__code">${d.name}</div>` +
      `<div class="district-badge__counts">` +
      `<span class="district-badge__num district-badge__num--aes" title="Эстетики">${aes}</span>` +
      `<span class="district-badge__sep">·</span>` +
      `<span class="district-badge__num district-badge__num--sub" title="Субкультуры">${sub}</span>` +
      `</div>` +
      `</div>`
    );
  }

  function buildDistricts() {
    Object.values(districtLayers).forEach((l) => map.removeLayer(l));
    Object.keys(districtLayers).forEach((k) => delete districtLayers[k]);

    Object.entries(DATA.districts).forEach(([code, d]) => {
      const circle = L.circle([d.lat, d.lng], {
        radius: 4200,
        color: COLORS.green,
        fillColor: COLORS.green,
        fillOpacity: 0.1,
        weight: 2,
        className: "district-zone",
      });
      circle.bindTooltip(districtBadgeHtml(d), {
        permanent: true,
        direction: "center",
        className: "district-badge-wrap",
        offset: [0, 0],
      });
      circle.on("click", () => showDistrictPanel(code));
      circle.addTo(map);
      districtLayers[code] = circle;
    });
  }

  function renderItemList() {
    const ul = document.getElementById("item-list");
    ul.innerHTML = "";
    [...DATA.items]
      .sort((a, b) => b.weight - a.weight)
      .forEach((item) => {
        const hidden =
          (item.category === "aesthetic" && !showAesthetic) ||
          (item.category === "subculture" && !showSubculture) ||
          (searchQuery && !item.name.toLowerCase().includes(searchQuery));
        const li = document.createElement("li");
        if (hidden) li.classList.add("is-hidden");
        const dotClass =
          item.category === "aesthetic"
            ? "item-list__dot--aesthetic"
            : "item-list__dot--subculture";
        const icon = iconPath(item.id);
      const iconHtml = icon
        ? `<img class="item-list__icon" src="${icon}" alt="" />`
        : `<span class="item-list__dot ${dotClass}"></span>`;
      li.innerHTML = `${iconHtml}<span>${item.name}</span> <small>(${item.weight})</small>`;
        li.addEventListener("click", () => {
          const m = DATA.markers.find((x) => x.itemId === item.id);
          if (m) {
            map.setView([m.lat, m.lng], 12);
            openModal(m);
          }
        });
        ul.appendChild(li);
      });
  }

  function refresh() {
    buildMarkers();
    renderItemList();
  }

  document.getElementById("filter-aesthetic").addEventListener("change", (e) => {
    showAesthetic = e.target.checked;
    refresh();
  });
  document.getElementById("filter-subculture").addEventListener("change", (e) => {
    showSubculture = e.target.checked;
    refresh();
  });
  slider.addEventListener("input", (e) => {
    minLocalWeight = Number(e.target.value);
    document.getElementById("weight-value").textContent = String(minLocalWeight);
    refresh();
  });
  document.getElementById("search").addEventListener("input", (e) => {
    searchQuery = e.target.value.trim().toLowerCase();
    refresh();
  });

  document.getElementById("modal-close").addEventListener("click", closeModal);
  document.getElementById("modal-backdrop").addEventListener("click", closeModal);
  document.getElementById("district-panel-close").addEventListener("click", hideDistrictPanel);
  document.getElementById("sidebar-toggle")?.addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("is-open");
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeModal();
      hideDistrictPanel();
    }
  });

  function fitMapToViewport() {
    map.invalidateSize({ animate: false });
  }

  window.addEventListener("load", () => {
    setTimeout(fitMapToViewport, 100);
  });
  window.addEventListener("resize", fitMapToViewport);

  buildDistricts();
  refresh();
  fitMapToViewport();
})();
