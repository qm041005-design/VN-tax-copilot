import Keycloak from "keycloak-js";
import { setAccessToken } from "./api";

const home = "http://127.0.0.1:13052/";
let init: Promise<Keycloak> | undefined;
function client() {
  return (init ??= (async () => {
    const kc = new Keycloak({
      url: "http://127.0.0.1:18082",
      realm: "thtax",
      clientId: "vntax-frontend",
    });
    await kc.init({
      pkceMethod: "S256",
      checkLoginIframe: false,
      redirectUri: home,
    });
    kc.onTokenExpired = () => {
      kc.updateToken(30)
        .then(() => setAccessToken(kc.token ?? null))
        .catch(() => {
          setAccessToken(null);
          window.dispatchEvent(new Event("vntax:unauthorized"));
        });
    };
    return kc;
  })());
}
export async function startSso() {
  if (location.origin !== new URL(home).origin) {
    location.assign(home);
    return;
  }
  await (await client()).login({ redirectUri: home });
}
export async function resumeSso() {
  if (!location.hash.includes("state=")) return;
  const kc = await client();
  if (!kc.authenticated || !kc.token)
    throw Error("Không thể xác nhận đăng nhập SSO.");
  setAccessToken(kc.token);
  sessionStorage.setItem("thtax52_sso", "1");
}
export async function endSso() {
  if (!sessionStorage.getItem("thtax52_sso")) return;
  sessionStorage.removeItem("thtax52_sso");
  await (await client()).logout({ redirectUri: home });
}
