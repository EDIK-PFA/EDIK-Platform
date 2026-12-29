package ma.edik.document.web;

import java.nio.file.*;
import java.util.UUID;
import ma.edik.document.domain.*;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.web.server.ResponseStatusException;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class DocumentControllerTest {
    @TempDir Path directory;
    DocumentRepository repo = mock(DocumentRepository.class);
    RabbitTemplate rabbit = mock(RabbitTemplate.class);

    @Test void invalidPdf() {
        var controller = new DocumentController(repo, rabbit, directory.toString());
        var file = new MockMultipartFile("file", "invalid".getBytes());
        assertThrows(ResponseStatusException.class, () -> controller.upload("alice", file));
        verifyNoInteractions(repo, rabbit);
    }

    @Test void storesPdfAndPublishesOnlyId() throws Exception {
        var controller = new DocumentController(repo, rabbit, directory.toString());
        var id = UUID.randomUUID();
        when(repo.save(any(Document.class))).thenAnswer(call -> {
            Document doc = call.getArgument(0);
            org.springframework.test.util.ReflectionTestUtils.setField(doc, "id", id);
            return doc;
        });
        var file = new MockMultipartFile("file", "../example.pdf", "application/pdf", "%PDF-1.7".getBytes());
        var doc = controller.upload("alice", file);
        assertEquals(DocumentStatus.PENDING, doc.getStatus());
        assertEquals("%PDF-1.7", Files.readString(directory.resolve(doc.getFilePath())));
        assertEquals("alice", org.springframework.test.util.ReflectionTestUtils.getField(doc, "ownerId"));
        verify(rabbit).convertAndSend("document.uploaded", id.toString());
        assertThrows(ResponseStatusException.class, () -> controller.get("bob", id));
        verify(repo).findByIdAndOwnerId(id, "bob");
    }
}
