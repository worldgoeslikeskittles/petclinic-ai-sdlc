/*
 * Copyright 2012-2025 the original author or authors.
 *
 * Licensed under the Apache License, Version 2.0 (the "License");
 * you may not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 *      https://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an "AS IS" BASIS,
 * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

package org.springframework.samples.petclinic;

import static org.assertj.core.api.Assertions.assertThat;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.DisabledInNativeImage;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.context.SpringBootTest.WebEnvironment;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.client.RestClient;

/**
 * Kubernetes probes and /actuator/info used by the stand (Deployment probes, preflight).
 */
@SpringBootTest(webEnvironment = WebEnvironment.RANDOM_PORT, properties = "app.env=stage")
@DisabledInNativeImage
class ActuatorEndpointsTests {

	@LocalServerPort
	int port;

	private ResponseEntity<String> get(String path) {
		return RestClient.builder()
			.baseUrl("http://localhost:" + port)
			.build()
			.get()
			.uri(path)
			.retrieve()
			.toEntity(String.class);
	}

	@Test
	void livenessAndReadinessAreUp() {
		for (String path : new String[] { "/actuator/health", "/actuator/health/liveness",
				"/actuator/health/readiness" }) {
			ResponseEntity<String> response = get(path);
			assertThat(response.getStatusCode()).as(path).isEqualTo(HttpStatus.OK);
			assertThat(response.getBody()).as(path).contains("\"status\":\"UP\"");
		}
	}

	@Test
	void infoContainsBuildVersionAndEnv() {
		ResponseEntity<String> response = get("/actuator/info");
		assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
		assertThat(response.getBody()).contains("\"build\"").contains("\"version\"").contains("\"env\":\"stage\"");
	}

}
