## Options

The three edge compute boards under consideration are:

1. **NovaBoard X1** – A budget-oriented option at $89, featuring an NPU up to 8 TOPS (datasheet) or 6 TOPS (independent review), 8 GB LPDDR4 memory, 15 W maximum draw, and a 1-year warranty. It ships in 2 weeks but relies on community support only.

2. **Helio Compute Module** – The mid-range option at $149, offering an NPU of 12 TOPS, 16 GB LPDDR5, 25 W maximum draw, 3-year warranty with phone support, and a setup engineer for the first installation. It ships in 6 weeks (currently backordered).

3. **Atlas SBC Pro** – The high-end option at $119, featuring an NPU of 10 TOPS, 8 GB LPDDR5, 20 W maximum draw, and a 2-year warranty. It ships in 1 week. Documentation is sparse, and several users report the setup guide is outdated.

## Comparison

All three boards run the same Linux image, as noted in the independent note. However, their performance, power, memory, and support differ:

- **NPU Performance**: The Helio Compute Module delivers the highest NPU performance at 12 TOPS, followed by the Atlas SBC Pro at 10 TOPS, and the NovaBoard X1 with the lowest at 6–8 TOPS.
- **Memory**: The Helio module offers the most memory at 16 GB LPDDR5, compared to the NovaBoard’s 8 GB LPDDR4 and the Atlas module’s 8 GB LPDDR5.
- **Power Consumption**: The Helio module consumes the most power at 25 W maximum draw, the NovaBoard at 15 W, and the Atlas module at 20 W maximum draw.
- **Warranty & Support**: The Helio module provides the most robust warranty (3 years) and phone support, while the NovaBoard offers only a 1-year warranty and community support. The Atlas module has a 2-year warranty but sparse documentation.
- **Shipping Times**: The Atlas module ships in 1 week, the NovaBoard in 2 weeks, and the Helio module in 6 weeks (currently backordered).

## Trade-offs

- **Budget vs. Performance**: The NovaBoard X1 is the most affordable option but offers the lowest NPU performance. The Helio module provides the highest performance but is the most expensive.
- **Memory vs. Power**: The Helio module balances memory and power consumption, offering the highest of both. The NovaBoard and Atlas modules trade off between lower memory (8 GB) and lower power consumption (15 W and 20 W).
- **Support & Documentation**: The Helio module offers the best support and warranty but ships last. The Atlas module offers the quickest shipping but has the least documentation.
- **Setup Ease**: The Helio module offers a setup engineer for the first installation, making it the easiest to set up initially. The NovaBoard and Atlas modules rely on community support and sparse documentation, respectively.

## Recommendation

The Helio Compute Module is the most suitable option for most use cases, offering the highest NPU performance, ample memory, robust warranty, and phone support. However, it is currently backordered and has the longest shipping time.

For a faster shipping option with good performance, the Atlas SBC Pro is a strong alternative, despite its sparse documentation. If budget is the primary constraint, the NovaBoard X1 provides the best value for money, though it lacks the performance and support of the other two options.

The recommendation depends on the specific requirements:

- **High Performance & Memory**: Choose the Helio Compute Module.
- **Quick Shipping & Good Support**: Choose the Atlas SBC Pro.
- **Budget-Friendly Option**: Choose the NovaBoard X1.