package ma.edik.gateway;

import static com.github.tomakehurst.wiremock.client.WireMock.*;

import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.cloud.contract.wiremock.AutoConfigureWireMock;
import org.springframework.http.HttpHeaders;
import org.springframework.test.web.reactive.server.WebTestClient;

/**
 * All backend URLs point to one WireMock server, so each test checks that the
 * gateway forwards a request to the right path on the right service.
 */
@SpringBootTest(
        webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {
            "DOCUMENT_URL=http://localhost:${wiremock.server.port}",
            "SEARCH_URL=http://localhost:${wiremock.server.port}",
            "AI_URL=http://localhost:${wiremock.server.port}"
        })
@AutoConfigureWireMock(port = 0)
class GatewayRoutesTest {

    @LocalServerPort int port;
    WebTestClient client;

    @BeforeEach
    void stubs() {
        // Real HTTP calls to the running gateway, as a browser would make them.
        client = WebTestClient.bindToServer().baseUrl("http://localhost:" + port).build();
        resetAllRequests();
        stubFor(get(urlEqualTo("/api/documents")).willReturn(okJson("[]")));
        stubFor(get(urlPathMatching("/api/documents/.+")).willReturn(okJson("{\"status\":\"PENDING\"}")));
        stubFor(post(urlEqualTo("/api/chat")).willReturn(okJson("{\"answer\":null}")));
        stubFor(get(urlEqualTo("/api/search")).willReturn(okJson("[]")));
        stubFor(get(urlEqualTo("/actuator/health")).willReturn(okJson("{\"status\":\"UP\"}")));
        stubFor(get(urlEqualTo("/health")).willReturn(okJson("{\"status\":\"UP\"}")));
    }

    @Test
    void routesDocumentList() {
        client.get().uri("/api/documents").exchange().expectStatus().isOk().expectBody().json("[]");
        verify(getRequestedFor(urlEqualTo("/api/documents")));
    }

    @Test
    void routesDocumentById() {
        client.get().uri("/api/documents/42").exchange().expectStatus().isOk();
        verify(getRequestedFor(urlEqualTo("/api/documents/42")));
    }

    @Test
    void routesChat() {
        client.post().uri("/api/chat").bodyValue("{\"question\":\"q\"}")
                .header(HttpHeaders.CONTENT_TYPE, "application/json")
                .exchange().expectStatus().isOk();
        verify(postRequestedFor(urlEqualTo("/api/chat")));
    }

    @Test
    void routesSearch() {
        client.get().uri("/api/search").exchange().expectStatus().isOk();
        verify(getRequestedFor(urlEqualTo("/api/search")));
    }

    @Test
    void healthRoutesRewriteToEachServiceHealthEndpoint() {
        client.get().uri("/api/health/documents").exchange().expectStatus().isOk();
        client.get().uri("/api/health/search").exchange().expectStatus().isOk();
        client.get().uri("/api/health/ai").exchange().expectStatus().isOk();
        verify(2, getRequestedFor(urlEqualTo("/actuator/health")));
        verify(1, getRequestedFor(urlEqualTo("/health")));
    }

    @Test
    void unknownPathIsNotForwarded() {
        client.get().uri("/api/unknown").exchange().expectStatus().isNotFound();
    }

    @Test
    void corsAllowsFrontendOrigin() {
        client.options().uri("/api/documents")
                .header(HttpHeaders.ORIGIN, "http://localhost:5173")
                .header(HttpHeaders.ACCESS_CONTROL_REQUEST_METHOD, "POST")
                .exchange()
                .expectStatus().isOk()
                .expectHeader().valueEquals(HttpHeaders.ACCESS_CONTROL_ALLOW_ORIGIN, "http://localhost:5173");
    }

    @Test
    void corsRejectsOtherOrigins() {
        client.options().uri("/api/documents")
                .header(HttpHeaders.ORIGIN, "http://evil.example")
                .header(HttpHeaders.ACCESS_CONTROL_REQUEST_METHOD, "POST")
                .exchange()
                .expectStatus().isForbidden();
    }
}
