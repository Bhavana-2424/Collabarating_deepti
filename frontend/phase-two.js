/* Pickup location, private driver documents and explicit live trip sharing. */
const Pickup = {
  source: null,
  click: 0,
  prepare() {
    const input = $("#bPickup");
    const field = $("#bForField");
    field.style.display = input.value.trim() ? "" : "none";
    field.hidden = !input.value.trim();
    $("#bFor").required = !field.hidden;
  },
  manual() {
    this.click++;
    $("#bUseLocation").disabled = false;
    if (this.source === "gps" || !$("#bPickup").value.trim()) $("#bFor").value = "";
    this.source = "manual";
    $("#bLocationHint").textContent = $("#bPickup").value.trim() ? "Choose who the ride is for below." : "Type the pickup or share your current location once.";
    this.prepare();
    Booking.summary();
  },
  reset() {
    this.source = null;
    this.click++;
    $("#bUseLocation").disabled = false;
    $("#bLocationHint").textContent = "Type the pickup or share your current location once.";
    this.prepare();
  },
  useCurrent() {
    const hint = $("#bLocationHint");
    if (!navigator.geolocation) {
      hint.textContent = "Location is unavailable. Type the pickup instead.";
      return;
    }
    const request = ++this.click;
    $("#bUseLocation").disabled = true;
    hint.textContent = "Requesting your current location…";
    navigator.geolocation.getCurrentPosition(({ coords }) => {
      if (request !== this.click) return;
      $("#bUseLocation").disabled = false;
      $("#bPickup").value = `${coords.latitude.toFixed(5)}, ${coords.longitude.toFixed(5)}`;
      $("#bFor").value = "self";
      this.source = "gps";
      hint.textContent = `Pickup pin set (reported accuracy ±${Math.round(coords.accuracy)} m). Check it before booking. This is not continuous tracking.`;
      this.prepare();
      Booking.summary();
    }, () => {
      if (request !== this.click) return;
      $("#bUseLocation").disabled = false;
      hint.textContent = "Could not get your location. Allow location in your browser or type the pickup instead.";
    }, { enableHighAccuracy: true, timeout: 12_000, maximumAge: 0 });
  }
};
Pickup.prepare();

function readLicenceImage(file) {
  if (!file || file.size > 2_000_000 || !["image/jpeg", "image/png", "image/webp"].includes(file.type)) {
    throw new Error("Choose a JPEG, PNG or WebP licence photo under 2 MB.");
  }
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(",")[1]);
    reader.onerror = () => reject(new Error("Could not read the licence photo."));
    reader.readAsDataURL(file);
  });
}
DriverApply.replaceLicence = async function(input) {
  const file = input.files[0];
  input.value = "";
  if (!file || !confirm("Replace the licence photo? This resets approval and takes your driver profile offline.")) return;
  try {
    const image = await readLicenceImage(file);
    await API.driverCall("/providers/me/licence", "PUT", { image });
    toast("Licence submitted for review", "ok");
    DriverPanel.load();
  } catch (error) { toast(error.message, "err"); }
};

const TripGPS = {
  id: null,
  timer: null,
  run: 0,
  inFlight: null,
  stopping: false,
  describe(position) {
    if (!position) return "No recent location shared";
    return `${Number(position.latitude).toFixed(5)}, ${Number(position.longitude).toFixed(5)} · Updated ${new Date(position.updated_at).toLocaleTimeString()}`;
  },
  async view(id) {
    try {
      const { position } = await API.driverCall(`/tracking/${id}`);
      Modal.open(`<h3>Driver location</h3><p>${esc(this.describe(position))}</p><p>Close and reopen to refresh.</p><button class="btn btn-ghost" onclick="Modal.close()">Close</button>`);
    } catch (error) { toast(error.message, "err"); }
  },
  start(id) {
    if (this.stopping) return toast("Wait for the previous sharing session to stop.", "info");
    if (!navigator.geolocation) return toast("Location needs permission and localhost or HTTPS.", "err");
    if (this.id === id) return toast("Location sharing is already on for this ride.", "info");
    if (this.id !== null) return toast("Stop the other ride's location sharing first.", "err");
    if (!confirm("Share your current location with this booking's rider and SafeHer administrators until you stop or the trip ends?")) return;
    this.id = id;
    const run = ++this.run;
    const token = Store.token();
    $("#stopGlobalTracking").style.display = "";
    const collect = () => {
      if (document.hidden || this.inFlight || this.run !== run || Store.token() !== token) return;
      navigator.geolocation.getCurrentPosition(({ coords }) => {
        if (this.run !== run || this.inFlight || Store.token() !== token) return;
        this.inFlight = API.driverCall(`/tracking/${id}`, "PUT", {
          latitude: coords.latitude, longitude: coords.longitude
        }).catch(error => {
          if (this.run === run) { toast(error.message, "err"); this.stop(); }
        }).finally(() => { this.inFlight = null; });
      }, () => {
        if (this.run === run) {
          toast("Could not get your GPS position. Check browser permission.", "err");
          this.stop();
        }
      }, { timeout: 10_000, maximumAge: 0, enableHighAccuracy: true });
    };
    collect();
    this.timer = setInterval(collect, 15_000);
  },
  async stop() {
    const id = this.id;
    if (id === null) return;
    this.stopping = true;
    this.run++;
    this.id = null;
    clearInterval(this.timer);
    $("#stopGlobalTracking").style.display = "none";
    try {
      await this.inFlight; // Do not race an already-started upload with removal.
      await API.driverCall(`/tracking/${id}`, "DELETE");
    } catch { /* The server's last point expires after 90 seconds. */ }
    finally { this.stopping = false; }
  }
};
const phaseTwoLogout = Auth.logout.bind(Auth);
Auth.logout = async function() {
  await TripGPS.stop();
  phaseTwoLogout();
};
setInterval(() => {
  if (!document.hidden && Store.user()?.role === "admin" && $("#page-admin").classList.contains("on")) {
    Admin.monitor();
  }
}, 10_000);
