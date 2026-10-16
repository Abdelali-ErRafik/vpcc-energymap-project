# Understanding V-PCC representations from zero

Let's learn this step by step, as if you're seeing V-PCC for the first time. You don't need to know the TMC2 source code yet, and you don't need advanced mathematics.

Our goal is to understand this transformation:
- ## 1. 3D Point Cloud
  
  A collection of 3D points describing an object
- ## 2. Patches
  
  Small surface regions extracted from the 3D object
- ## 3. 2D Atlases
  
  2D images containing projected patches, geometry, and attributes
- ## 4. Compressed Streams
  
  Compressed video data plus occupancy and reconstruction information
  
  By the end, you'll understand what each representation contains, why it exists, and how the encoder transforms one into the next.
- # Part 1 — What is a 3D point cloud?
  
  ![NeRF Point Cloud Test (Luma AI) - Download Free 3D model by JFN (@db4) [d89b4c5] - Sketchfab](https://images.openai.com/static-rsc-4/gTfARuG9epGNVlTc9AfA5pVRKkGTwMTaNrJC_IHEUZ_brFjxGgYMIaP6KY1qZqnJMkpAw9SPA8KqfFfHMOxw__fqM5PHDoOPLuvrq8vsbUA4kL7FNF_lMixKtRMsgeeWyI1LWOusX_asLBfic3ik36rLeWofC-_K-n_QuCzAku4?purpose=inline)
  
  ![Bildgebung und Sensorik -  Fraunhofer IOF](https://images.openai.com/static-rsc-4/953ViOlciyyPKGUb5tQrgL3jZJtcfRIH7mrlrq13UVFW0dlhLAt2XaqtxgELqYFTOZGdZW7zAuai41odCRb2MfqcKP-QJTq_A1slB4hW6T5PmLsIY5UHDTKxOaMB3pqP4_72UjMrphL9pQw_Oc4NJmozHXxDjKItCB0rEtby_Wo?purpose=inline)
  
  ![Surflo: Consistent 3D Surface Flow Model with Global State](https://images.openai.com/static-rsc-4/9fZCNFxfPNvUwz01sp5mAA0A6cL1jlGg0KzHu9MQCHAIAlpqw7AxcnqsE9SsLXRRHffxK0uyeTBVETszDqRAqlkFwL8luFGYauY3RU9q2IWjXq1SJyl20jMkSz0iHx_Wy_kp1ArDz6uvM6nRpTrYR5edxwcqgl_87FMRdJsq25A?purpose=inline)
  
  7
  
  Imagine that you scan a person with a 3D scanner. Instead of storing the person as a solid object, the scanner records many points in 3D space.
  
  Each point has a position:
  
  \[
  P=(x,y,z)
  \]
- \(x\): horizontal position.
- \(y\): vertical position.
- \(z\): depth.
  
  A point may also have a color:
  
  \[
  P=(x,y,z,R,G,B)
  \]
  
  Here, \(R,G,B\) describe the red, green and blue components of its color.
  
  For example:
  
  | Point | x | y | z | Color |
  | A | 1.0 | 2.0 | 0.5 | Red |
  | B | 1.2 | 2.0 | 0.5 | Green |
  | C | 1.0 | 2.2 | 0.5 | Blue |
  
  These are illustrative values, not measurements from a real scan.
  
  Every row describes one point. Millions of points together can represent the surface of a person, a car, a building, or another object.
  
  Important: A point cloud is not necessarily a solid object. It is a collection of sampled points that describes the object's visible surface.
- ## Why do we need V-PCC?
  
  Traditional video codecs such as HEVC are designed to compress 2D images and video. They don't directly understand a list of 3D points with coordinates.
  
  V-PCC solves this by converting the 3D surface into 2D representations that video codecs can compress.
  
  Think of it this way:
- A point cloud is like a 3D object made from dots.
- V-PCC finds ways to project those dots onto 2D surfaces.
- Those 2D surfaces become images.
- A video codec compresses the images.
- Additional information tells the decoder how to reconstruct the 3D points.
  
  This is the central idea behind Video-based Point Cloud Compression.
- # Part 2 — From a point cloud to patches
  
  This is one of the most important concepts in V-PCC.
- ## 2.1 What is a patch?
  
  A patch is a region of a 3D surface that can be projected onto a 2D plane.
  
  Imagine looking at a person. You can see the front of the face, the sides of the head, the front of the body, and other surface regions.
  
  If you try to represent the entire person with one flat image, you cannot easily capture all the surface geometry without losing information or creating distortions.
  
  Instead, V-PCC divides the surface into smaller regions called patches.
  
  ![Point cloud enhancement by projection sampling | Journal on Image and Video Processing | Springer Nature Link](https://images.openai.com/static-rsc-4/e8tjNkswQo-kcME2dTZB8ABl4jQDqYyb8a9wqnJzVNJxwA8O_WURmofi0PcbAyN_dBmSULaHdgO9LCCnkYBSPBrjq4yVFblhdAwyCqixDxe0wkLJuzBV8x8lXtqOmxcF1lAmQcg7YDkd3uXrZNQrkDVE8ttjb-rcAVOIbeA4pxw?purpose=inline)
  
  [jivp-eurasipjournals.springeropen.com](https://jivp-eurasipjournals.springeropen.com/articles/10.1186/s13640-025-00665-4)
  
  Imagine a simplified person represented by three patches:
- Patch A: the front of the body.
- Patch B: a side-facing region.
- Patch C: the back-facing region.
  
  These names are only an illustration. The encoder does not necessarily create exactly these three patches, and it does not have to divide a person according to body parts.
  
  The actual patches depend on the geometry, surface orientation, segmentation algorithm, and encoder settings.
- ## 2.2 Why not put everything into one patch?
  
  Consider a ball.
  
  If you look at the ball from the front, you can see its front-facing surface. But the back-facing surface cannot be represented correctly by the same simple projection without complications.
  
  Now imagine a person, a tree, or a complicated object. Its surface has many different orientations.
  
  One projection direction cannot represent every surface region efficiently.
  
  So V-PCC identifies regions that can be projected in a suitable direction and handles them as separate patches.
  
  The general process includes:
- Analyze the point cloud's surface directions.
- Assign points to suitable projection regions.
- Group related points into patches.
- Store information about each patch so the decoder knows how to reconstruct it.
  
  The precise implementation is more complicated, but this is the main idea.
- ## 2.3 What information does a patch need?
  
  A patch is more than a list of points. The encoder must preserve enough information to map its 2D representation back to 3D.
  
  Depending on the implementation, patch metadata can include information such as:
- The patch's position on the 2D atlas.
- Its 2D dimensions.
- Its projection orientation.
- Its position in the original 3D space.
- Parameters describing how its geometry is reconstructed.
  
  Think of this information as an instruction card attached to each patch.
  
  The projected image contains the samples; the metadata tells the decoder how those samples relate to the original 3D surface.
  
  Why this matters for EnergyMap: patch generation can require substantial computation because the encoder must analyze the geometry, organize points and form patches. But we will measure its actual cost rather than assume it is the most expensive stage.
- # Part 3 — From patches to 2D representations
  
  Now we have patches representing different regions of the 3D surface.
  
  The next step is to project them onto 2D planes.
- ## 3.1 What does projection mean?
  
  Projection means representing 3D points using 2D coordinates.
  
  A 3D point has coordinates:
  
  \[
  (x,y,z)
  \]
  
  After projection onto a plane, it can be represented by:
  
  \[
  (u,v)
  \]
  
  The coordinates \(u\) and \(v\) describe a location on a 2D image.
  
  For example, a simple projection onto a plane might use:
  
  \[
  u=x,\qquad v=y
  \]
  
  This is only a simplified mathematical example. Actual V-PCC projection depends on the patch's orientation and projection parameters.
  
  The challenge is that the 2D coordinates alone cannot always tell us the original depth of a point. We need additional geometry information to reconstruct it.
- ## 3.2 The important difference between geometry and color
  
  Let's imagine a small patch from a person's face.
  
  We need to represent two different things:
- Where the surface points are in 3D.
- What colors those points have.
  
  These are different kinds of information, so V-PCC handles them through different representations.
- ### Geometry representation
  
  The geometry representation describes the surface's spatial structure.
  
  In a simplified example, suppose a projected patch contains three points:
  
  | 2D position | Depth |
  | (0, 0) | 12 |
  | (1, 0) | 15 |
  | (0, 1) | 14 |
  
  The 2D positions tell us where the samples lie in the projected image. The depth values tell us how far along the projection direction they are.
  
  The numbers here are illustrative. Actual geometry coding can use quantized depth values and more complex rules.
- ### Attribute representation
  
  An attribute representation stores properties associated with the projected surface, such as color.
  
  For example:
  
  | 2D position | Red | Green | Blue |
  | (0, 0) | 220 | 80 | 70 |
  | (1, 0) | 210 | 75 | 65 |
  | (0, 1) | 230 | 90 | 80 |
  
  These values describe the color samples corresponding to the projected points.
  
  Remember the distinction:
- Geometry tells us about the shape and spatial positions.
- Attributes tell us about properties such as color.
  
  You need both if you want to reconstruct a colored point cloud.
- # Part 4 — What is a 2D atlas?
  
  This is the next key concept.
  
  An atlas is a 2D canvas on which multiple projected patches are arranged.
  
  Imagine you have several photographs cut into irregular pieces. Instead of storing every piece as a separate image, you arrange the pieces on a larger rectangular canvas.
  
  That's the basic idea of atlas packing in V-PCC.
  
  ![Frontiers | An Overview of the MPEG Standard for Storage and Transport of Visual Volumetric Video-Based Coding](https://images.openai.com/static-rsc-4/D4N8WoqDNI-OmERC2AjWVJc9BqMSCYlgstEcK6k_DdRQJ_h2j_9fTTqfzTozu14_h8tqRhfRQMooRPN2T0541ledH0aC0WN2CWKaHJBtRSqElHfequhCrYFb8XCUQsp-1RGWEfuPpofB1SWBbaeSY0qhnfFAS4pEwxLnyRFz4SY?purpose=inline)
  
  [frontiersin.org](https://www.frontiersin.org/journals/signal-processing/articles/10.3389/frsip.2022.883943/full)
- ## 4.1 Why do we need an atlas?
  
  Suppose an encoder produces 50 patches.
  
  One approach would be to store each patch as a separate image. But that would create many separate images and introduce additional overhead.
  
  Instead, the encoder places the patches onto one or more rectangular 2D canvases.
  
  The process is called patch packing.
  
  For example, imagine four patches:
- ### Patch A
- ### Patch B
- ### Patch C
- ### Patch D
  
  Patch packing
  
  A
  
  B
  
  C
  
  D
  
  One simplified packed atlas
  
  This example uses rectangular patches purely for simplicity. Real patches can have irregular shapes, and their packing is more complex.
- ## 4.2 Does the atlas contain the original colors?
  
  Not necessarily.
  
  The word atlas describes the arrangement of projected patches on a 2D canvas. Different atlases can carry different kinds of information.
  
  In V-PCC, we should distinguish three important representations.
  
  ![World’s first real-time encoder development for point-cloud-compression compliant with the latest international standard. | KDDI Research, Inc.](https://images.openai.com/static-rsc-4/On1iirq8GWrrh7eygqFzAz_lA4xoUQr5MrbTX-fHZfiAfEOtPz1YoA9XqoU8aKoLKSj4f2-2ipwO2JfDQOq9bKsnt3mBYwLuKOn3nS4BXsGRJUjyRboMLtXIzpqZCVgBucwptnzKO4a2LRchIv6VG2C41073NfshCdZFgBB-kE8?purpose=inline)
  
  1. Geometry atlas
  
  Contains geometry-related values for the projected patches, commonly represented as depth values.
  
  ![Chenlei Lv | Publications](https://images.openai.com/static-rsc-4/JlL94kH0sBR74kafBcavr-WrW17jgCTZI3_XnGq2OOS7bVLRwYVKpSJq1g7tDZNA-5ljeicXnvgp3uP_IzlojXQJBoyN56juiKrNpn9Te90V4_jxtAHRxYXDpMXwyDqcsK2cSG6VtEhIuK8dz4Ymosk-JbAaPCb_Jc-8pYiO9I0?purpose=inline)
  
  2. Attribute atlas
  
  Contains attributes such as color, arranged according to the patch layout.
  
  ![Improved Patch Packing and Refining Segmentation for the V-PCC Standard](https://images.openai.com/static-rsc-4/u6ho4lEap1b-ln3nGO7pZFKBPCSyemQ75qs9Wb-NByQKC6XAjVNsbBzWY2gTy_DDt4EReVW0uxivoukTOAjv1qxYvwQVo1A3B1FL8VDggVHhuoY5mzZEg1IYHPpMWqzPwsEXo09qEqrxMj9rD9TuklYXaVk8MPjxHV2B15oUBHo?purpose=inline)
  
  3. Occupancy map
  
  Indicates which atlas locations correspond to valid projected samples and which are empty.
  
  These representations are related, but they are not interchangeable.
- ## 4.3 What is an occupancy map?
  
  Imagine a rectangular atlas with patches in some locations and empty space in others.
  
  The decoder needs to know which locations correspond to actual projected points.
  
  An occupancy map provides that information.
  
  For a beginner-friendly example, imagine a binary map:
- `1` means a location contains valid projected data.
- `0` means it is empty.
  
  A tiny illustrative occupancy map could look like this:
  
  ```
  1 1 1 0 0
  1 1 1 0 0
  0 1 1 1 1
  0 0 1 1 1
  ```
  
  This is a simplified illustration, not the exact storage format of a TMC2 occupancy map.
  
  The important idea is that the geometry and attribute representations alone do not fully explain which positions correspond to valid samples.
  
  Why occupancy matters: without the necessary occupancy information, the decoder could confuse empty canvas regions with actual surface samples.
- ## 4.4 What about empty spaces and padding?
  
  When patches are packed onto a rectangular atlas, some locations remain empty.
  
  Image compression works with rectangular images, so the encoder may process the pixels surrounding patches to improve coding efficiency.
  
  For example, padding or dilation can extend useful neighboring values into empty areas.
  
  Think of a small colored patch surrounded by black pixels. If you leave a sharp boundary between the patch and the empty region, the video encoder may spend bits representing that boundary.
  
  Padding can make the surrounding region more suitable for compression.
  
  However, the decoder must still distinguish valid points from padding. That is another reason occupancy information and patch metadata are important.
  
  This is also relevant to your project because image processing adds computational work before video encoding.
- # Part 5 — From 2D atlases to compressed streams
  
  Now we have the 2D representations. How do we compress them?
  
  The key is that V-PCC uses video compression technology to compress its 2D representations.
- ## 5.1 What is a video codec?
  
  A video codec is software that compresses and decompresses video.
  
  For example, HEVC (also known as H.265) is a video compression standard. It is designed to reduce the amount of data needed to store video while preserving enough information to reconstruct it.
  
  TMC2 can use a conventional video encoder to compress the geometry and attribute video sequences generated by the V-PCC process.
  
  Instead of compressing the original 3D point cloud directly, the system compresses the 2D representations.
- ## 5.2 What happens to each representation?
  
  Geometry video
  
  Geometry atlas images are encoded into a compressed geometry stream.
  
  Attribute video
  
  Color or other attribute atlas images are encoded into a compressed attribute stream.
  
  Occupancy information
  
  Occupancy information is encoded using its associated coding process.
  
  Patch and other metadata
  
  The decoder receives the information it needs to interpret the compressed representations and reconstruct the point cloud.
  
  These components are then organized into a V-PCC bitstream.
  
  A bitstream is the encoded data that can be stored or transmitted. It is not simply a compressed image: it contains the necessary coded components and information for reconstructing the point cloud.
- ## 5.3 What does the decoder do?
  
  The decoder performs the reverse process in broad terms:
- Reads the V-PCC bitstream.
- Decodes the compressed geometry and attribute representations.
- Recovers occupancy information and patch metadata.
- Uses the patch information and geometry values to recover the 3D positions.
- Associates the appropriate attributes with the reconstructed points.
  
  The result is a reconstructed 3D point cloud.
  
  It may not be identical to the original point cloud. Lossy compression can introduce differences in geometry and color, depending on the coding settings.
- # Part 6 — Put everything together
  
  Let's use a simple example: a 3D scan of a person.
  
  ![Frontiers | An Overview of the MPEG Standard for Storage and Transport of Visual Volumetric Video-Based Coding](https://images.openai.com/static-rsc-4/D4N8WoqDNI-OmERC2AjWVJc9BqMSCYlgstEcK6k_DdRQJ_h2j_9fTTqfzTozu14_h8tqRhfRQMooRPN2T0541ledH0aC0WN2CWKaHJBtRSqElHfequhCrYFb8XCUQsp-1RGWEfuPpofB1SWBbaeSY0qhnfFAS4pEwxLnyRFz4SY?purpose=inline)
  
  ![Point cloud enhancement by projection sampling | Journal on Image and Video Processing | Springer Nature Link](https://images.openai.com/static-rsc-4/e8tjNkswQo-kcME2dTZB8ABl4jQDqYyb8a9wqnJzVNJxwA8O_WURmofi0PcbAyN_dBmSULaHdgO9LCCnkYBSPBrjq4yVFblhdAwyCqixDxe0wkLJuzBV8x8lXtqOmxcF1lAmQcg7YDkd3uXrZNQrkDVE8ttjb-rcAVOIbeA4pxw?purpose=inline)
  
  ![Chenlei Lv | Publications](https://images.openai.com/static-rsc-4/JlL94kH0sBR74kafBcavr-WrW17jgCTZI3_XnGq2OOS7bVLRwYVKpSJq1g7tDZNA-5ljeicXnvgp3uP_IzlojXQJBoyN56juiKrNpn9Te90V4_jxtAHRxYXDpMXwyDqcsK2cSG6VtEhIuK8dz4Ymosk-JbAaPCb_Jc-8pYiO9I0?purpose=inline)
  
  7
  
  Follow the data through the pipeline:
- Original point cloud: the person is represented by a collection of 3D points with positions and possibly colors.
- Patch generation: the encoder identifies surface regions that can be projected in suitable directions.
- Projection: each patch is mapped from 3D into a 2D representation. Geometry and attributes are represented separately.
- Packing: the patches are arranged on 2D atlas canvases.
- Image processing: the encoder prepares the representations for compression, including applicable padding or dilation operations.
- Compression: the geometry and attribute videos are encoded, and occupancy and metadata information are coded.
- Bitstream generation: the coded components are organized into the compressed V-PCC output.
  
  That is the fundamental transformation you need to understand before studying TMC2.
- # Part 7 — Why this matters for your EnergyMap project
  
  Now let's connect these concepts to your research question.
  
  You want to understand which parts of V-PCC consume the most time and computational resources.
  
  Different operations do different kinds of work:
  
  | Operation | What it does | Why it may cost computation |
  | Point-cloud processing | Reads and organizes 3D points | Processing large point sets |
  | Segmentation and patch generation | Groups points into projectable regions | Geometry analysis and grouping |
  | Projection | Maps 3D surface samples to 2D | Coordinate transformations and sample processing |
  | Patch packing | Places patches on atlases | Searching for valid placements |
  | Atlas generation and image processing | Produces and prepares geometry and attribute images | Creating and processing image data |
  | Video encoding | Compresses the 2D representations | Motion/spatial prediction, transforms and coding |
  | Metadata and occupancy coding | Encodes reconstruction information | Additional processing and bitstream generation |
  
  These are candidate categories for investigation, not a ranking of actual execution costs. The precise boundaries must be established from the selected TMC2 implementation.
  
  For example, if video encoding consumes most of the runtime, optimizing patch packing may have a limited effect on total execution time. If patch generation dominates for particular sequences, the conclusion may be different.
  
  That is exactly what profiling will help us discover.
- ## Part 8 — Check your understanding
  
  Try these five questions before we move to the TMC2 source code.
  
  1. What is a point cloud?
  
  A collection of points in 3D space
  
  A compressed 2D image
  
  A list of video frames
  
  2. Why does V-PCC generate patches?
  
  To remove all color information
  
  To divide the surface into regions that can be projected into 2D
  
  To compress the final bitstream directly
  
  3. What is a 2D atlas?
  
  A list of 3D coordinates
  
  A video codec
  
  A 2D canvas containing packed projected patches
  
  4. What is the difference between geometry and attributes?
  
  Geometry describes spatial structure; attributes include color
  
  They always contain identical data
  
  Geometry only means the number of patches
  
  5. What does video encoding do in V-PCC?
  
  Directly turns the original point cloud into a 2D photo
  
  Compresses the generated 2D video representations
  
  Replaces all patch metadata
  
  Check my answers
  
  Once these representations are clear, the next step is to understand how TMC2 actually implements them—which source-code modules generate patches, create atlases, encode geometry and attributes, and produce the final bitstream. That is where we can begin defining reliable measurement boundaries for EnergyMap.