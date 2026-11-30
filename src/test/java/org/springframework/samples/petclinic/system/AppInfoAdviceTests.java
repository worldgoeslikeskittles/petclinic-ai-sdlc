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

package org.springframework.samples.petclinic.system;

import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.not;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.content;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.model;

import org.junit.jupiter.api.Nested;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.DisabledInNativeImage;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.webmvc.test.autoconfigure.WebMvcTest;
import org.springframework.test.context.aot.DisabledInAotMode;
import org.springframework.test.web.servlet.MockMvc;

@DisabledInNativeImage
@DisabledInAotMode
class AppInfoAdviceTests {

	@Nested
	@WebMvcTest(controllers = WelcomeController.class, properties = "app.env=stage")
	class Stage {

		@Autowired
		private MockMvc mockMvc;

		@Test
		void showsYellowStageBanner() throws Exception {
			mockMvc.perform(get("/"))
				.andExpect(model().attribute("appEnv", "stage"))
				.andExpect(content().string(containsString("env-banner env-stage")))
				.andExpect(content().string(containsString("id=\"app-version\"")));
		}

	}

	@Nested
	@WebMvcTest(controllers = WelcomeController.class, properties = "app.env=PROD")
	class Prod {

		@Autowired
		private MockMvc mockMvc;

		@Test
		void showsRedProdBanner() throws Exception {
			mockMvc.perform(get("/"))
				.andExpect(model().attribute("appEnv", "prod"))
				.andExpect(content().string(containsString("env-banner env-prod")));
		}

	}

	@Nested
	@WebMvcTest(controllers = WelcomeController.class)
	class Dev {

		@Autowired
		private MockMvc mockMvc;

		@Test
		void noBannerInDev() throws Exception {
			mockMvc.perform(get("/"))
				.andExpect(model().attribute("appEnv", "dev"))
				.andExpect(content().string(not(containsString("id=\"env-banner\""))));
		}

	}

}
