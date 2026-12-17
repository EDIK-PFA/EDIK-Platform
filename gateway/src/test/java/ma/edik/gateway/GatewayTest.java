package ma.edik.gateway;

import com.sun.net.httpserver.HttpServer;
import java.net.InetSocketAddress;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.reactive.server.WebTestClient;
import reactor.core.publisher.Mono;
import static org.mockito.Mockito.when;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class GatewayTest {
    static HttpServer backend;
    @Autowired WebTestClient client;
    @MockitoBean ReactiveJwtDecoder decoder;

    @DynamicPropertySource
    static void setup(DynamicPropertyRegistry registry) throws Exception {
        backend = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
        backend.createContext("/api/documents", exchange -> {
            var headers = exchange.getRequestHeaders();
            boolean valid = "alice".equals(headers.getFirst("X-User-Id")) && !headers.containsKey("Authorization");
            exchange.sendResponseHeaders(valid ? 204 : 400, -1);
            exchange.close();
        });
        backend.start();
        registry.add("DOCUMENT_URL", () -> "http://127.0.0.1:" + backend.getAddress().getPort());
    }

    @AfterAll static void close() { backend.stop(0); }

    @Test void anonymousDenied() {
        client.get().uri("/api/documents").exchange().expectStatus().isUnauthorized();
    }

    @Test void overwritesUntrustedIdentity() {
        var jwt = Jwt.withTokenValue("test").header("alg","RS256").subject("alice").build();
        when(decoder.decode("test")).thenReturn(Mono.just(jwt));
        client.get().uri("/api/documents").header("Authorization","Bearer test")
            .header("X-User-Id","bob").exchange().expectStatus().isNoContent();
    }
}
