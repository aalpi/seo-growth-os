# Structured Data and the Entity Graph

Structured data helps engines understand what a page is about and which real-world entities it describes, and it unlocks eligible rich results. It is not a ranking shortcut and it does not guarantee a rich result.

## Rules

- Use JSON-LD, generated server-side from the same data that renders the visible page (one source of truth, no drift).
- Mark up only what users can see on the page. Hidden, misleading or fabricated markup (fake reviews, invisible FAQs, wrong prices) breaks Google's structured data policies and can trigger a manual action.
- Use the most specific type (for example `Dentist` instead of `LocalBusiness`) and fill the required plus recommended properties from Google's documentation for that feature.
- Connect nodes with stable `@id` values (`https://www.example.com/#organization`) inside one `@graph`, so Organization, WebSite, WebPage, BreadcrumbList, Product or Article and authors form one entity graph.
- Validate every template with the Rich Results Test and the Schema Markup Validator, then monitor Search Console enhancement reports. Add a structured-data check to the release QA (see `operating-model.md`).
- Check the current search gallery before promising a rich result (`freshness.md` lists deprecated and restricted types).

## Which types by site type

| Site type | Core types | Notes |
|---|---|---|
| Every site | Organization (or a specific subtype), WebSite, WebPage, BreadcrumbList | Homepage carries the full Organization node; other pages reference it by `@id` |
| E-commerce | Product, Offer, AggregateRating, Review, MerchantReturnPolicy, OfferShippingDetails, ProductGroup for variants | Prices and availability must match the page and the Merchant Center feed |
| Publisher or blog | Article / NewsArticle / BlogPosting, Person (author), ProfilePage for author pages | Accurate dates; author pages with credentials |
| Local business | The specific LocalBusiness subtype per location, with address, geo, opening hours | Same NAP as Google Business Profile |
| SaaS or apps | SoftwareApplication (rating, offers), Organization, FAQ content visible (markup optional) | Pricing pages should be crawlable HTML |
| Video-led | VideoObject with Clip or SeekToAction | Video must be the main content of the page |
| Events, jobs, courses, recipes, datasets, forums | Event, JobPosting, Course list, Recipe, Dataset, DiscussionForumPosting / QAPage | Type-specific requirements |

## Pattern: site-wide entity graph (homepage or every page)

```json
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Organization",
      "@id": "https://www.example.com/#organization",
      "name": "Example",
      "legalName": "Example Retail Ltd.",
      "url": "https://www.example.com/",
      "logo": {
        "@type": "ImageObject",
        "url": "https://www.example.com/assets/logo-512.png",
        "width": 512,
        "height": 512
      },
      "sameAs": [
        "https://www.linkedin.com/company/example",
        "https://www.instagram.com/example",
        "https://www.youtube.com/@example",
        "https://www.wikidata.org/wiki/Q00000000"
      ],
      "contactPoint": [
        {
          "@type": "ContactPoint",
          "contactType": "customer service",
          "telephone": "+1-555-0100",
          "email": "support@example.com",
          "availableLanguage": ["en", "es"]
        }
      ],
      "address": {
        "@type": "PostalAddress",
        "streetAddress": "100 Example Street",
        "addressLocality": "Example City",
        "addressRegion": "CA",
        "postalCode": "90000",
        "addressCountry": "US"
      }
    },
    {
      "@type": "WebSite",
      "@id": "https://www.example.com/#website",
      "url": "https://www.example.com/",
      "name": "Example",
      "alternateName": ["Example Store", "example.com"],
      "publisher": { "@id": "https://www.example.com/#organization" },
      "inLanguage": "en-US"
    },
    {
      "@type": "WebPage",
      "@id": "https://www.example.com/running-shoes/#webpage",
      "url": "https://www.example.com/running-shoes/",
      "name": "Running Shoes",
      "isPartOf": { "@id": "https://www.example.com/#website" },
      "breadcrumb": { "@id": "https://www.example.com/running-shoes/#breadcrumb" },
      "inLanguage": "en-US"
    },
    {
      "@type": "BreadcrumbList",
      "@id": "https://www.example.com/running-shoes/#breadcrumb",
      "itemListElement": [
        { "@type": "ListItem", "position": 1, "name": "Home", "item": "https://www.example.com/" },
        { "@type": "ListItem", "position": 2, "name": "Running Shoes", "item": "https://www.example.com/running-shoes/" }
      ]
    }
  ]
}
```

## Pattern: product with merchant-listing details

```json
{
  "@context": "https://schema.org",
  "@type": "Product",
  "@id": "https://www.example.com/products/runner-41/#product",
  "name": "Example Runner 41 Men's Running Shoe",
  "image": [
    "https://www.example.com/img/runner-41-1x1.jpg",
    "https://www.example.com/img/runner-41-4x3.jpg",
    "https://www.example.com/img/runner-41-16x9.jpg"
  ],
  "description": "Lightweight, cushioned running shoe for daily training.",
  "sku": "RUN41-M-001",
  "gtin13": "0000000000000",
  "brand": { "@type": "Brand", "name": "Example Brand" },
  "aggregateRating": { "@type": "AggregateRating", "ratingValue": 4.7, "reviewCount": 312 },
  "offers": {
    "@type": "Offer",
    "url": "https://www.example.com/products/runner-41/",
    "priceCurrency": "USD",
    "price": 129.00,
    "availability": "https://schema.org/InStock",
    "itemCondition": "https://schema.org/NewCondition",
    "shippingDetails": {
      "@type": "OfferShippingDetails",
      "shippingRate": { "@type": "MonetaryAmount", "value": 0, "currency": "USD" },
      "shippingDestination": { "@type": "DefinedRegion", "addressCountry": "US" },
      "deliveryTime": {
        "@type": "ShippingDeliveryTime",
        "handlingTime": { "@type": "QuantitativeValue", "minValue": 0, "maxValue": 1, "unitCode": "DAY" },
        "transitTime": { "@type": "QuantitativeValue", "minValue": 1, "maxValue": 3, "unitCode": "DAY" }
      }
    },
    "hasMerchantReturnPolicy": {
      "@type": "MerchantReturnPolicy",
      "applicableCountry": "US",
      "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
      "merchantReturnDays": 30,
      "returnMethod": "https://schema.org/ReturnByMail",
      "returnFees": "https://schema.org/FreeReturn"
    }
  }
}
```

Variants (sizes, colors) use `ProductGroup` with `hasVariant` and `variesBy`, each variant a `Product` with its own offer.

## Pattern: article with author entity

```json
{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": "How to Raise Your Credit Score: A 9-Step Guide",
  "image": ["https://www.example.com/img/credit-score-16x9.jpg"],
  "datePublished": "2026-03-10T09:00:00-05:00",
  "dateModified": "2026-11-02T14:30:00-05:00",
  "author": [
    {
      "@type": "Person",
      "name": "Jane Doe",
      "url": "https://www.example.com/authors/jane-doe/",
      "jobTitle": "Senior Finance Editor",
      "sameAs": ["https://www.linkedin.com/in/example-profile"]
    }
  ],
  "publisher": {
    "@type": "Organization",
    "name": "Example",
    "url": "https://www.example.com/"
  }
}
```

## Pattern: local business (one node per location page)

```json
{
  "@context": "https://schema.org",
  "@type": "Dentist",
  "@id": "https://www.example.com/downtown/#localbusiness",
  "name": "Example Dental Downtown",
  "url": "https://www.example.com/downtown/",
  "telephone": "+1-555-0101",
  "image": "https://www.example.com/img/downtown-clinic.jpg",
  "priceRange": "$$",
  "address": {
    "@type": "PostalAddress",
    "streetAddress": "5 Example Avenue",
    "addressLocality": "Example City",
    "addressRegion": "CA",
    "postalCode": "90000",
    "addressCountry": "US"
  },
  "geo": { "@type": "GeoCoordinates", "latitude": 34.0522, "longitude": -118.2437 },
  "openingHoursSpecification": [
    {
      "@type": "OpeningHoursSpecification",
      "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"],
      "opens": "09:00",
      "closes": "19:00"
    }
  ]
}
```

## Entity SEO

Engines and language models reason about entities (organizations, people, products, places) and their relationships. Make the brand an unambiguous entity:
- One canonical description of the organization, reused consistently on the About page, Organization markup, Google Business Profile, social bios, directories and press kits.
- `sameAs` links to authoritative profiles; a Wikidata item when the organization meets notability guidelines (never fabricate notability or write promotional Wikipedia pages).
- Author and expert entities: author pages with credentials, `Person` markup with `sameAs`, consistent names across the web.
- Product entities: consistent product names, GTINs and specs across the site, feeds and retailers.
- Claim and maintain the Knowledge Panel; correct wrong facts through the feedback process with sources.

Structured data also helps AI systems parse a page, but only when it matches the visible content; it does not replace clear, extractable writing.
