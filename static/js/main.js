(function () {
  "use strict";

  // Dropdown menyular
  document.querySelectorAll(".dropdown").forEach(function (dd) {
    var btn = dd.querySelector(".dropdown-btn");
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      var open = !dd.classList.contains("open");
      document.querySelectorAll(".dropdown.open").forEach(function (o) { o.classList.remove("open"); });
      dd.classList.toggle("open", open);
      btn.setAttribute("aria-expanded", open);
    });
  });
  document.addEventListener("click", function () {
    document.querySelectorAll(".dropdown.open").forEach(function (o) { o.classList.remove("open"); });
  });

  // Mobil menyu
  var burger = document.getElementById("burger");
  var nav = document.getElementById("mainnav");
  if (burger && nav) {
    burger.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      burger.setAttribute("aria-expanded", open);
    });
  }

  // Bosh sahifa slayderi
  var hero = document.getElementById("hero");
  if (hero) {
    var slides = hero.querySelectorAll(".slide");
    var dots = hero.querySelectorAll(".dots button");
    var cur = 0, timer;
    var show = function (i) {
      slides[cur].classList.remove("active");
      if (dots[cur]) dots[cur].classList.remove("active");
      cur = (i + slides.length) % slides.length;
      slides[cur].classList.add("active");
      if (dots[cur]) dots[cur].classList.add("active");
    };
    var start = function () {
      clearInterval(timer);
      if (slides.length > 1) timer = setInterval(function () { show(cur + 1); }, 7000);
    };
    dots.forEach(function (d, i) { d.addEventListener("click", function () { show(i); start(); }); });
    start();
  }

  // Gorizontal ro'yxatlar
  document.querySelectorAll(".scroller").forEach(function (sc) {
    var track = sc.querySelector(".track");
    sc.querySelectorAll(".scroll-btn").forEach(function (b) {
      b.addEventListener("click", function () {
        var dir = b.classList.contains("next") ? 1 : -1;
        track.scrollBy({ left: dir * track.clientWidth * 0.85, behavior: "smooth" });
      });
    });
  });

  // Treyler: bosilgandagina YouTube yuklanadi (sahifa tez ochiladi)
  document.querySelectorAll(".lite-yt").forEach(function (box) {
    box.addEventListener("click", function () {
      var f = document.createElement("iframe");
      f.src = box.dataset.src;
      f.title = "Treyler";
      f.allow = "autoplay; encrypted-media; picture-in-picture; fullscreen";
      f.allowFullscreen = true;
      f.referrerPolicy = "strict-origin-when-cross-origin";
      box.innerHTML = "";
      box.appendChild(f);
    }, { once: true });
  });

  // Sevimlilar (sahifani qayta yuklamasdan)
  document.querySelectorAll(".fav-form").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var btn = form.querySelector(".fav");
      fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest" },
        credentials: "same-origin"
      }).then(function (r) { return r.json(); }).then(function (d) {
        btn.classList.toggle("on", d.favorite);
        btn.setAttribute("aria-pressed", d.favorite);
        btn.querySelector(".fav-label").textContent = d.favorite ? "Sevimlilarda" : "Sevimlilarga";
      }).catch(function () { form.submit(); });
    });
  });

  // Jonli qidiruv
  var input = document.getElementById("search-input");
  var box = document.getElementById("suggest");
  if (input && box && window.SEARCH_API) {
    var t, sel = -1, ctrl;
    var esc = function (s) {
      return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
      });
    };
    var hide = function () { box.hidden = true; sel = -1; };
    input.addEventListener("input", function () {
      clearTimeout(t);
      var q = input.value.trim();
      if (q.length < 2) { hide(); return; }
      t = setTimeout(function () {
        if (ctrl) ctrl.abort();
        ctrl = new AbortController();
        fetch(window.SEARCH_API + "?q=" + encodeURIComponent(q), { signal: ctrl.signal })
          .then(function (r) { return r.json(); })
          .then(function (d) {
            if (!d.results.length) {
              box.innerHTML = '<a class="all" href="/qidiruv/?q=' + encodeURIComponent(q) + '">Hech narsa topilmadi</a>';
            } else {
              box.innerHTML = d.results.map(function (m) {
                var img = m.poster ? '<img src="' + esc(m.poster) + '" alt="">' : '<span class="ph"></span>';
                return '<a href="' + esc(m.url) + '">' + img + '<span><b>' + esc(m.title) + '</b><br><span class="s-meta">' +
                  esc(m.year || "") + (m.rating ? " · ★ " + m.rating.toFixed(1) : "") + "</span></span></a>";
              }).join("") + '<a class="all" href="/qidiruv/?q=' + encodeURIComponent(q) + '">Barcha natijalar →</a>';
            }
            box.hidden = false; sel = -1;
          }).catch(function () {});
      }, 250);
    });
    input.addEventListener("keydown", function (e) {
      var items = box.querySelectorAll("a");
      if (box.hidden || !items.length) return;
      if (e.key === "ArrowDown" || e.key === "ArrowUp") {
        e.preventDefault();
        if (items[sel]) items[sel].classList.remove("sel");
        sel = (sel + (e.key === "ArrowDown" ? 1 : -1) + items.length) % items.length;
        items[sel].classList.add("sel");
      } else if (e.key === "Enter" && items[sel]) {
        e.preventDefault();
        window.location = items[sel].href;
      } else if (e.key === "Escape") {
        hide();
      }
    });
    document.addEventListener("click", function (e) {
      if (!box.contains(e.target) && e.target !== input) hide();
    });
  }
})();
